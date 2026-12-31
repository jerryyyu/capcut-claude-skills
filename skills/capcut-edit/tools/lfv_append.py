"""lfv_append.py "<draft>" --from <first DJI file> --to <last DJI file> [--folder DIR] [--new --donor 1208] [--apply]
Append raw HORIZONTAL footage (full length, capture order) to an LFV draft, skipping clips already in it.
  --from/--to   inclusive DJI file names (e.g. DJI_20261008194720_0547_D.MP4 … DJI_20261010045242_0958_D.MP4)
  --folder      default: ~/Documents/DJI/<YYYY-MM of --from>
  --new         create the draft first by duplicating --donor (a horizontal LFV draft) and emptying it
Clips keep live audio (vlogs mix VO with live beats); mute later per the copyright audit."""

import argparse
import glob
import os
import sys

from draftlib import (
    ROOT, S, add_footage, backup, dji_folder, duplicate, end, index, load, probe, refs_ok, save, tracks,
)  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--from", dest="first", required=True)
    ap.add_argument("--to", dest="last", required=True)
    ap.add_argument("--folder")
    ap.add_argument("--new", action="store_true")
    ap.add_argument("--donor", default="1208")
    ap.add_argument("--apply", action="store_true")
    o = ap.parse_args()

    if o.new and os.path.exists(f"{ROOT}/{o.draft}"):
        sys.exit(f"{o.draft} already exists")
    if o.new and o.apply:
        duplicate(o.donor, o.draft)
    draft, _ = load(o.donor if o.new and not o.apply else o.draft)
    idx = index(draft)
    video = next(tracks(draft, "video"))
    template = video["segments"][0 if o.new else -1]
    if o.new:
        draft["tracks"] = [video]
        video["segments"] = []

    have: set[str] = set() if o.new else {os.path.basename(m["path"]) for m in draft["materials"]["videos"]}
    paths = sorted(glob.glob(f"{o.folder or dji_folder(o.first)}/DJI_*_D.MP4"))
    wanted = [p for p in paths if o.first <= os.path.basename(p) <= o.last and os.path.basename(p) not in have]
    clips = [c for c in map(probe, wanted) if c.width > c.height]
    if not clips:
        sys.exit("nothing to add")

    before = at = max(map(end, video["segments"]), default=0)
    for clip in clips:
        seg = add_footage(draft, idx, template, clip, at)
        seg["volume"] = 1.0
        video["segments"].append(seg)
        at += clip.duration
    draft["duration"] = at
    used = {s["material_id"] for t in draft["tracks"] for s in t["segments"]}
    draft["materials"]["videos"] = [m for m in draft["materials"]["videos"] if m["id"] in used]
    assert refs_ok(draft)
    print(
        f"{o.draft}: +{len(clips)} horizontal clips "
        f"({os.path.basename(clips[0].path)} … {os.path.basename(clips[-1].path)}), "
        f"{len(video['segments'])} clips, {before / S / 60:.1f} → {at / S / 60:.1f} min"
    )
    if o.apply:
        if not o.new:
            backup(o.draft)
        save(o.draft, draft, at)
        print("saved")


if __name__ == "__main__":
    main()
