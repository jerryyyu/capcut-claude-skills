"""add_label.py "<draft>" <clip index> "<text>"  — split a food label (y -0.697) at a clip.
The food label covering that clip's start is cut to end there; a clone with the new text runs
from the clip start to where the old label ended. Use for a dish the creator adds after the pass."""

import sys

from draftlib import (
    S, add_segment, clone, end, index, is_dish_label, load, place, save, set_text, start, tracks,
)  # fmt: skip


def main(name: str, clip: int, text: str) -> None:
    draft, _ = load(name)
    idx = index(draft)
    cut = start(next(tracks(draft, "video"))["segments"][clip])
    track, old = next(
        (t, s)
        for t in tracks(draft, "text")
        for s in t["segments"]
        if is_dish_label(idx, s) and start(s) < cut < end(s)
    )
    new, material = clone(old, idx, draft)
    set_text(material, text)
    place(new, cut, end(old))
    place(old, start(old), cut)
    add_segment(track, new)
    save(name, draft)
    print(f"{name}: {text!r} {cut / S:.2f}-{end(new) / S:.2f}s")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
