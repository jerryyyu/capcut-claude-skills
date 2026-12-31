"""add_rating.py "<draft>" <stars>  — rating on the last clip (size 13, y 0.169); the last
food label (y -0.697) is cut to end where the rating starts. Clones that label's styling."""

import sys

from draftlib import (
    S, SMALL, STARS, add_segment, clone, end, index, is_dish_label, is_subtitle, load, place, save, segments,
    set_size, set_text, start, text_of, tracks,
)  # fmt: skip


def main(name: str, rating: str) -> None:
    draft, _ = load(name)
    idx = index(draft)
    captions = [s for s in segments(draft, "text") if not is_subtitle(idx, s)]
    if any("Recommend" in (text_of(idx, s) or "") for s in captions):
        sys.exit("already rated")
    last = next(tracks(draft, "video"))["segments"][-1]
    label = max((s for s in captions if is_dish_label(idx, s)), key=start)
    place(label, start(label), min(end(label), start(last)))
    new, material = clone(label, idx, draft)
    set_text(material, rating)
    set_size(material, SMALL)
    place(new, start(last), end(last))
    new["clip"]["transform"]["y"] = 0.169
    lane = next(
        t
        for t in tracks(draft, "text")
        if t["segments"]
        and not is_subtitle(idx, t["segments"][0])
        and all(end(s) <= start(last) or start(s) >= end(last) for s in t["segments"])
    )
    new["track_render_index"] = lane["segments"][0].get("track_render_index", new.get("track_render_index"))
    add_segment(lane, new)
    save(name, draft)
    print(
        f"{name}: rating {start(new) / S:.2f}-{end(new) / S:.2f}s; {text_of(idx, label)!r} ends {start(new) / S:.2f}s"
    )


if __name__ == "__main__":
    main(sys.argv[1], STARS[int(sys.argv[2])])
