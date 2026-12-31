"""fix_vo_files.py "<draft>" [--apply] — copy recorded-VO files a draft references (draft-relative
##_draftpath_placeholder_…##/audio_record/…) in from whichever other draft actually holds them.
Matches on file name + material duration; renames on a name clash and repoints the material."""

from __future__ import annotations

import os
import shutil
import sys

from draftlib import ROOT, Draft, Material, load, require_closed, save

FOLDER = "audio_record/"


def recordings(draft: Draft) -> list[Material]:
    return [
        m for m in draft["materials"].get("audios", []) if m.get("type") == "record" and FOLDER in m.get("path", "")
    ]


def file_of(material: Material) -> str:
    return material["path"].split(FOLDER)[1]


def holders(name: str) -> dict[tuple[str, int], str]:
    """(file, duration) -> the first other draft that references that recording and has the file."""
    found: dict[tuple[str, int], str] = {}
    for other in os.listdir(ROOT):
        if other.startswith(".") or other == name or not os.path.isdir(f"{ROOT}/{other}/{FOLDER}"):
            continue
        try:
            draft, _ = load(other)
        except (OSError, ValueError, KeyError):  # a broken draft can't lend files
            continue
        for m in recordings(draft):
            if os.path.exists(f"{ROOT}/{other}/{FOLDER}{file_of(m)}"):
                found.setdefault((file_of(m), m["duration"]), other)
    return found


def main(name: str, *, apply: bool) -> None:
    if apply:
        require_closed()
    draft, _ = load(name)
    folder = f"{ROOT}/{name}/{FOLDER}"
    sources = holders(name)
    copied: set[str] = set()
    fixed = missing = 0
    for m in recordings(draft):
        file = file_of(m)
        if os.path.exists(folder + file) and file not in copied:
            continue
        source = sources.get((file, m["duration"]))
        if source is None:
            print("NOT FOUND", file)
            missing += 1
            continue
        target = file
        if file in copied or os.path.exists(folder + file):
            target = f"{source.replace(' ', '_').replace('(', '').replace(')', '')}_{file}"
        copied.add(target)
        fixed += 1
        print(f"{file} <- {source}" + (f" as {target}" if target != file else ""))
        if apply:
            os.makedirs(folder, exist_ok=True)
            shutil.copy2(f"{ROOT}/{source}/{FOLDER}{file}", folder + target)
            m["path"] = m["path"].split(FOLDER)[0] + FOLDER + target
    print(f"{name}: {fixed} files to copy, {missing} not found")
    if apply and fixed:
        save(name, draft, draft["duration"])
        print("saved")


if __name__ == "__main__":
    main(sys.argv[1], apply="--apply" in sys.argv)
