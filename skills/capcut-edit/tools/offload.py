"""Relink drafts to SSD copies and trash the local clips.
usage: offload.py plan.json [--allow-slow-vo]   (plan = {"drafts": {"<draft>": [[local, ssd], ...]}})
Re-verifies each pair by size, refuses if any OTHER draft still uses a local file,
rewrites exact paths in every draft file, then moves the locals to the Trash (never rm).
Footage stays local until its draft has a recorded voiceover at speed."""

import os
import subprocess
import sys

from draftlib import ROOT, load, read_json, read_raw, replace_paths, require_closed
from vo_check import slow_vo


def relink(name: str, pairs: list[tuple[str, str]]) -> None:
    if not any(a.get("type") == "record" for a in load(name)[0]["materials"].get("audios", [])):
        sys.exit(f"{name}: no voiceover recorded yet - footage stays local")
    slow = slow_vo(name)
    if slow and "--allow-slow-vo" not in sys.argv:
        sys.exit(f"{name}: voiceover not sped up yet {slow} - footage stays local (--allow-slow-vo to override)")
    for local, ssd in pairs:
        assert os.path.exists(ssd) and os.path.getsize(local) == os.path.getsize(ssd), (local, ssd)
    replace_paths(name, pairs)
    paths = [m["path"] for m in load(name)[0]["materials"].get("videos", [])]
    missing = [p for p in paths if not p.startswith("##") and not os.path.exists(p)]
    assert not missing, (name, "missing after relink", missing[:3])
    print(name, "relinked", len(pairs))


def main() -> None:
    plan: dict[str, list[tuple[str, str]]] = read_json(sys.argv[1])["drafts"]
    require_closed()
    for name, pairs in plan.items():
        relink(name, pairs)
    clips = [local for pairs in plan.values() for local, _ in pairs]
    for name in os.listdir(ROOT):
        info = f"{ROOT}/{name}/draft_info.json"
        if not name.startswith(".") and os.path.exists(info):
            text = read_raw(info)
            used = [p for p in clips if p in text]
            assert not used, (name, "still uses", used[:2])
    subprocess.run(["trash", *clips], check=True)
    print("trashed", len(clips), "local clips")


if __name__ == "__main__":
    main()
