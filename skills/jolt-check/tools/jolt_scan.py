#!/usr/bin/env python3
"""jolt_scan.py "<draft>" [--out DIR] [--reuse] [--all] [--min PX] [--rows N]     (read-only, macOS)

Finds camera jolts in the first/last 0.7 s of every clip as it is used on the timeline, and draws each hit as a strip of
frames so a person can check it. Motion = global image shift in px (1920 wide) added up per 0.1 s.
Steady clips measure 0-12. A hit is an edge >= --min (default 40) that is also > 3x the clip's own middle + 10, so
steady pans don't count. Hits of 500+ are nearly always a car or person crossing the frame, so they are listed apart and
only drawn with --all.
Writes DIR/scan.json and DIR/jolts-1.jpg ... (N rows each). --reuse redraws from an earlier scan.json."""

from __future__ import annotations

import argparse
import glob
import json
import os
import statistics
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from typing import Literal, NamedTuple, TypedDict, Union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../capcut-edit/tools"))
from draftlib import ROOT, S, Index, Segment, index, load, read_json, segments, start

EDGE = 0.7  # seconds looked at on each side of a clip
FALSE_ALARM = 500


class Used(TypedDict):
    at: float
    dur: float
    id: str
    path: str
    src: tuple[float, float]
    speed: float


class Unreadable(Used):
    bad: Literal[1]


class Scanned(Used):
    head: float
    mid: float
    tail: float


Scan = Union[Scanned, Unreadable]


class Hit(NamedTuple):
    clip: Scanned
    side: Literal["START", "END"]
    px: float

    def __str__(self) -> str:
        at = self.clip["at"] + (self.clip["dur"] if self.side == "END" else 0)
        name, middle = os.path.basename(self.clip["path"]), self.clip["mid"]
        return f"{int(at // 60)}:{at % 60:04.1f}  {name}  {self.side}  {self.px:.0f} px (middle {middle:.0f})"

    def frames(self) -> list[float]:
        first, last = self.clip["src"]
        if self.side == "START":
            return [first + t for t in (0.02, 0.15, 0.3, 0.45, 0.7)]
        return [last - t for t in (0.7, 0.45, 0.3, 0.15, 0.04)]


def tool(name: str) -> str:
    source, binary = f"{HERE}/{name}.swift", f"{HERE}/bin/{name}"
    if not os.path.exists(binary) or os.path.getmtime(binary) < os.path.getmtime(source):
        os.makedirs(f"{HERE}/bin", exist_ok=True)
        subprocess.run(["swiftc", "-O", source, "-o", binary], check=True, stderr=subprocess.DEVNULL)
    return binary


def motion(shake: str, path: str, first: float, last: float) -> list[float]:
    """Distance moved in each 0.1 s."""
    out = subprocess.run([shake, path, f"{first:.3f}", f"{last:.3f}"], capture_output=True, text=True, check=False)
    moved: defaultdict[int, list[float]] = defaultdict(lambda: [0, 0])
    for fields in map(str.split, out.stdout.splitlines()):
        if len(fields) == 3:
            t, x, y = map(float, fields)
            step = moved[int((t - first) * 10)]
            step[0] += x
            step[1] += y
    return [(x**2 + y**2) ** 0.5 for _, (x, y) in sorted(moved.items())]


def clips_to_scan(name: str) -> list[Used]:
    """Every video clip of 0.2 s or more; not photos or rendered cards."""
    draft, _ = load(name)
    idx: Index = index(draft)

    def used(s: Segment) -> Used:
        path, source = idx[s["material_id"]].material["path"], s["source_timerange"]
        if path.startswith("##_draftpath_placeholder_"):
            path = f"{ROOT}/{name}" + path.split("##", 2)[2]
        return {
            "at": start(s) / S,
            "dur": s["target_timerange"]["duration"] / S,
            "id": s["id"],
            "path": path,
            "src": (source["start"] / S, source["start"] / S + source["duration"] / S),
            "speed": s.get("speed") or 1,
        }

    clips = [used(s) for s in segments(draft, "video") if idx[s["material_id"]].material.get("type") == "video"]
    return [c for c in clips if f"/{name}/assets/" not in c["path"] and c["src"][1] - c["src"][0] >= 0.2]


def scan(clip: Used) -> Scan:
    first, last = clip["src"]
    if last - first < 0.8:  # sizzle cuts: too short for a steady middle, so judge the whole clip
        moved = motion(tool("shake"), clip["path"], first, last)
        return {**clip, "head": max(moved), "mid": 0, "tail": 0} if moved else {**clip, "bad": 1}
    middle, edge = (first + last) / 2, min(EDGE, (last - first) / 3)
    windows = [(first, first + edge), (middle - 0.3, middle + 0.3), (last - edge, last)]
    head, mid, tail = (motion(tool("shake"), clip["path"], a, b) for a, b in windows)
    if not (head and mid and tail):
        return {**clip, "bad": 1}
    return {**clip, "head": max(head), "mid": statistics.median(mid), "tail": max(tail)}


def draw(hits: list[Hit], first: int, out: str, path: str) -> None:
    rows = [{"label": f"{n}.  {h}", "path": h.clip["path"], "times": h.frames()} for n, h in enumerate(hits, first)]
    with open(f"{out}/rows.json", "w", encoding="utf-8") as f:
        json.dump(rows, f)
    subprocess.run([tool("strips"), f"{out}/rows.json", path], check=True)
    print(path)


def arguments() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft")
    ap.add_argument("--out")
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--min", type=float, default=40)
    ap.add_argument("--rows", type=int, default=10)
    return ap.parse_args()


def main() -> None:
    o = arguments()
    short = o.draft.replace(" ", "").replace("(", "_").replace(")", "")
    out: str = o.out or os.path.expanduser(f"~/.cache/jolt-check/{short}")
    os.makedirs(out, exist_ok=True)
    scans: list[Scan]
    if o.reuse:
        scans = read_json(f"{out}/scan.json")
    else:
        tool("shake")  # build it once, before the threads need it
        with ThreadPoolExecutor(6) as pool:
            scans = list(pool.map(scan, clips_to_scan(o.draft)))
        with open(f"{out}/scan.json", "w", encoding="utf-8") as f:
            json.dump(scans, f)

    ok = [c for c in scans if "bad" not in c]
    edges = [h for c in ok for h in (Hit(c, "START", c["head"]), Hit(c, "END", c["tail"]))]
    hits = sorted((h for h in edges if h.px >= o.min and h.px > 3 * h.clip["mid"] + 10), key=lambda h: -h.px)
    likely, traffic = [h for h in hits if h.px < FALSE_ALARM], [h for h in hits if h.px >= FALSE_ALARM]
    print(
        f"{o.draft}: {len(ok)} clips checked, {len(scans) - len(ok)} unreadable, {len(likely)} to look at, "
        f"{len(traffic)} probably something crossing the frame"
    )
    show = likely + (traffic if o.all else [])
    for n, h in enumerate(show, 1):
        print(f"{n:3d}  {h}")
    if traffic and not o.all:
        print("Probably false alarms (--all draws them):", *traffic, sep="\n      ")
    for old in glob.glob(f"{glob.escape(out)}/jolts-*.jpg"):
        os.remove(old)
    for page, k in enumerate(range(0, len(show), o.rows), 1):
        draw(show[k : k + o.rows], k + 1, out, f"{out}/jolts-{page}.jpg")


if __name__ == "__main__":
    main()
