"""Queue draft edits while CapCut is open; apply them all the moment it quits.

  capcut_queue.py add --drafts "1102" "1102 (1)" --desc "subs + labels" -- python3 alt_subs.py "1102" --apply
  capcut_queue.py list
  capcut_queue.py run             # apply now if CapCut is closed (exit 2 if open)
  capcut_queue.py watch [--hours 8]  # wait for CapCut to quit, then run; exits when done

Each job: backs up its drafts once (~/Movies/CapCut Backups), re-checks CapCut right
before running, runs its command from this tools dir, and lands in queue/done/ with
its output. If CapCut reopens mid-batch, the remaining jobs stay pending.
Run `watch` with run_in_background so Claude is notified when the batch finishes."""

from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
import time
from typing import TypedDict

from draftlib import backup, capcut_running, read_json

TOOLS = os.path.dirname(os.path.abspath(__file__))
PENDING = f"{os.path.dirname(TOOLS)}/queue/pending"
DONE = f"{os.path.dirname(TOOLS)}/queue/done"
BLOCKED, TIMED_OUT = 2, 3  # exit codes


class Job(TypedDict):
    drafts: list[str]
    desc: str
    cmd: list[str]
    queued: str


def pending() -> list[str]:
    return sorted(glob.glob(f"{PENDING}/*.json"))


def write(path: str, job: object) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(job, f, ensure_ascii=False, indent=1)


def add(job: Job) -> None:
    if not job["cmd"]:
        sys.exit("no command")
    path = f"{PENDING}/{time.strftime('%Y%m%d-%H%M%S')}-{len(pending()):03d}.json"
    write(path, job)
    print("queued", os.path.basename(path), "—", job["desc"])


def show() -> None:
    for path in pending():
        job: Job = read_json(path)
        print(os.path.basename(path), "|", job["desc"], "|", ", ".join(job["drafts"]))
    print(len(pending()), "pending")


def run_job(path: str) -> None:
    job: Job = read_json(path)
    for draft in filter(None, job["drafts"]):
        backup(draft)
    env = {**os.environ, "PYTHONPATH": TOOLS}
    r = subprocess.run(job["cmd"], cwd=TOOLS, capture_output=True, text=True, check=False, env=env)
    out = (r.stdout + r.stderr)[-4000:]
    write(f"{DONE}/{os.path.basename(path)}", {**job, "rc": r.returncode, "out": out, "ran": time.ctime()})
    os.remove(path)
    print(f"{'FAIL' if r.returncode else 'OK  '} {job['desc']} [{', '.join(job['drafts'])}]")
    if r.returncode:
        print("   " + out.strip().replace("\n", "\n   ")[-1500:])


def run() -> int:
    if not pending():
        print("queue empty")
    for path in pending():
        if capcut_running():
            print("CapCut is open — the rest stays queued")
            return BLOCKED
        run_job(path)
    return 0


def watch(hours: float) -> int:
    deadline = time.time() + hours * 3600
    while time.time() < deadline:
        if not pending():
            return run()
        if not capcut_running():
            time.sleep(3)  # let CapCut finish its final save
            if not capcut_running():
                return run()
        time.sleep(3)
    print("timed out; jobs still pending")
    return TIMED_OUT


def main() -> int:
    ap = argparse.ArgumentParser()
    commands = ap.add_subparsers(dest="command", required=True)
    adding = commands.add_parser("add")
    adding.add_argument("--drafts", nargs="*", default=[])
    adding.add_argument("--desc", required=True)
    adding.add_argument("cmd", nargs=argparse.REMAINDER)
    commands.add_parser("list")
    commands.add_parser("run")
    commands.add_parser("watch").add_argument("--hours", type=float, default=8)
    o = ap.parse_args()
    os.makedirs(PENDING, exist_ok=True)
    os.makedirs(DONE, exist_ok=True)
    if o.command == "run":
        return run()
    if o.command == "watch":
        return watch(o.hours)
    if o.command == "list":
        show()
    else:
        cmd: list[str] = o.cmd[1:] if o.cmd[:1] == ["--"] else o.cmd
        add({"drafts": o.drafts, "desc": o.desc, "cmd": cmd, "queued": time.ctime()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
