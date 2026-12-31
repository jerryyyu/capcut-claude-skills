"""Flag voiceover clips that were never sped up (house style: record audio at 1.2x).
usage: vo_check.py "<draft>" ["<draft>" ...]   -> exit 1 if any VO clip is at ~1.0x
Speeds of 1.1-1.3 are treated as deliberate nudges; only ~1.0x is flagged."""

import sys

from draftlib import S, load, segments, start


def slow_vo(name: str) -> list[tuple[str, float]]:
    draft, _ = load(name)
    recorded = {a["id"]: a for a in draft["materials"].get("audios", []) if a.get("type") == "record"}
    return [
        (recorded[s["material_id"]].get("name", ""), start(s) / S)
        for s in segments(draft, "audio")
        if s["material_id"] in recorded and s.get("speed", 1.0) < 1.05
    ]


if __name__ == "__main__":
    slow = [(name, clip, at) for name in sys.argv[1:] for clip, at in slow_vo(name)]
    for name, clip, at in slow:
        print(f"{name}: {clip} at {at:.1f}s is still 1.0x")
    sys.exit(bool(slow))
