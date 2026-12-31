"""lfv_to_sfv.py job.json [--apply] — build a NEW vertical SFV draft from a stop in a recorded LFV:
the LFV's own recorded VO lines for that stop + the vertical clips shot there, then the standard SFV pass
(trim to per-clip durations, mute, grade, title stack, labels, optional rating) and copy the VO .aac files in.

job.json:
{ "lfv": "1024",                       LFV draft holding the recorded VO (1.2x)
  "donor": "1018 (5)",                 any vertical SFV draft to duplicate (canvas/settings)
  "draft": "1214",                     NEW draft name (must not exist)
  "pieces": [[327.0, 347.17]],         LFV timeline seconds of the VO to use, in order (gaps are closed up)
  "clips": ["DJI_20261003112936_0087_D.MP4", …],   vertical clips in the order they should play
  "folder": "~/Documents/DJI/2026-10", optional; default from the first clip's date
  "durs": [2.0, …],                    seconds per clip; should sum to the VO length (script warns if not)
  "starts": [0.4, …],                  optional in-point per clip (default 0)
  "title": "Ugly\\nBakery", "above": "Cream Bread", "under": "Mangwon Seoul",
  "labels": [[6, "peach cream bread"]], "stars": null }"""

from __future__ import annotations

import os
import sys

import fix_vo_files
import sfv_pass
from draftlib import (
    ROOT, S, Draft, Segment, add_footage, clone, dji_folder, duplicate, end, index, load, new_id, probe, read_json,
    refs_ok, save, start, tracks,
)  # fmt: skip


class Job(sfv_pass.Job):
    lfv: str
    donor: str
    pieces: list[tuple[float, float]]
    clips: list[str]


def add_clips(draft: Draft, paths: list[str]) -> None:
    idx = index(draft)
    video = next(tracks(draft, "video"))
    template = video["segments"][0]
    video["segments"] = []
    draft["tracks"] = [video]
    draft["duration"] = 0
    for path in paths:
        footage = probe(path)
        if footage.width > footage.height:
            print("WARNING horizontal clip in an SFV:", os.path.basename(path))
        video["segments"].append(add_footage(draft, idx, template, footage, draft["duration"]))
        draft["duration"] += footage.duration


def add_voiceover(draft: Draft, lfv_name: str, pieces: list[tuple[float, float]]) -> int:
    """Copy the recorded lines inside each piece, closed up from 0. Returns their total length."""
    lfv, _ = load(lfv_name)
    idx = index(lfv)
    recorded = [
        (t, s) for t in tracks(lfv, "audio") for s in t["segments"]
        if idx[s["material_id"]].material.get("type") == "record"
    ]  # fmt: skip
    lines: list[Segment] = []
    at = 0
    for first, last in pieces:
        hits = [(t, s) for t, s in recorded if start(s) < last * S and end(s) > first * S]
        if not hits:
            sys.exit(f"no recorded VO between {first} and {last}s in {lfv_name}")
        if not lines:
            track = min(hits, key=lambda hit: start(hit[1]))[0]
            draft["tracks"].append({**track, "id": new_id(), "segments": lines})
        for line in sorted((s for _, s in hits), key=start):
            begin, until = max(int(first * S), start(line)), min(int(last * S), end(line))
            speed = line.get("speed", 1.0)
            new, _ = clone(line, idx, draft)
            new["source_timerange"] = {
                "start": line["source_timerange"]["start"] + int((begin - start(line)) * speed),
                "duration": int((until - begin) * speed),
            }
            new["target_timerange"] = {"start": at, "duration": until - begin}
            at += until - begin
            lines.append(new)
    return at


def main(job: Job, *, apply: bool) -> None:
    name = job["draft"]
    if os.path.exists(f"{ROOT}/{name}"):
        sys.exit(f"{name} already exists — pick a new name")
    folder = os.path.expanduser(job.get("folder") or dji_folder(job["clips"][0]))
    paths = [f"{folder}/{c}" for c in job["clips"]]
    missing = [p for p in paths if not os.path.exists(p)]
    assert not missing, missing
    if apply:
        duplicate(job["donor"], name)
    draft, _ = load(name if apply else job["donor"])
    add_clips(draft, paths)
    voice = add_voiceover(draft, job["lfv"], job["pieces"])
    assert refs_ok(draft)
    total = sum(job.get("durs", []))
    hint = "" if abs(total - voice / S) < 0.4 else "  ← adjust durs to match the VO"
    print(f"{name}: {len(paths)} clips, VO {voice / S:.1f}s, durs sum {total:.1f}s{hint}")
    if apply:
        save(name, draft, draft["duration"])
        print("built")
        sfv_pass.run(job, apply=True)
        fix_vo_files.main(name, apply=True)


if __name__ == "__main__":
    main(read_json(sys.argv[1]), apply="--apply" in sys.argv)
