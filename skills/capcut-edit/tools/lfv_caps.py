"""lfv_caps.py "<draft>" plan.json [--apply] — LFV-style on-screen text, cloned from the Seoul LFV (1024) styles.
plan.json: [[clip, kind, text, sub?], …] in footage order. clip = DJI file name (preferred: survives edits)
or timeline index. kinds:
  T  stop title  "Name" + area underneath (sub = area)     A  area-only card (text = area)
  L  dish label at the bottom (y −0.62)                     D  day card "Day N" (sub = "Inje, Sokcho, …")
Titles/area cards hold 2.0 s, labels 2.3 s, day cards 2.6 s, each cut short by the next one in its lane.
Appends to existing lanes (creates them on a draft with no text yet); rows already present are skipped."""

from __future__ import annotations

import copy
import json
import os
import sys
from typing import NamedTuple

from draftlib import (
    S, Draft, Index, Material, Segment, Track, add_segment, clone, commit, compact, index, is_subtitle, load, near,
    new_id, place, read_json, refs_ok, set_text, start, text_of, tracks, u16,
)  # fmt: skip

GAP = "\n\n\n\n"  # a stop title is "Name" + GAP + "Area" in one caption


class Style(NamedTuple):
    donor_text: str
    lane: str
    seconds: float


STYLES = {
    "T": Style(f"LOL Park{GAP}Jongno", "title", 2.0),
    "A": Style(f"{GAP}Seongsu", "title", 2.0),
    "L": Style("banana latte", "label", 2.3),
    "D": Style("Day 1", "day", 2.6),
    "Dsub": Style("Seoul- Gangnam, Seongsu", "day_sub", 2.6),
}


class Row(NamedTuple):
    clip: str | int
    kind: str
    text: str
    sub: str | None = None


class Donor(NamedTuple):
    idx: Index
    captions: dict[str, tuple[Track, Segment]]


def load_donor() -> Donor:
    draft, _ = load("1024")
    idx = index(draft)
    by_text = {text_of(idx, s): (t, s) for t in tracks(draft, "text") for s in t["segments"][::-1]}
    return Donor(idx, {kind: by_text[style.donor_text] for kind, style in STYLES.items()})


def lane_of(idx: Index, track: Track) -> str | None:
    first = track["segments"][0]
    text, y = text_of(idx, first), first["clip"]["transform"]["y"]
    if text is None or is_subtitle(idx, first):
        return None
    lanes = {
        "day": text.startswith("Day "),
        "title": GAP in text,
        "day_sub": near(y, -0.2927),
        "label": near(y, -0.62, 0.02),
    }
    return next((lane for lane, matches in lanes.items() if matches), None)


def set_title(material: Material, text: str) -> None:
    """The name and the area have a style each."""
    content = json.loads(material["content"])
    split = u16(text[: text.index(GAP)] + GAP)
    content["text"] = text
    content["styles"][0]["range"] = [0, split]
    content["styles"][1]["range"] = [split, u16(text)]
    material["content"] = compact(content)


def captions_of(row: Row) -> list[tuple[str, str]]:
    """(kind, on-screen text) for each caption a plan row makes."""
    if row.kind == "T":
        return [("T", f"{row.text}{GAP}{row.sub}")]
    if row.kind == "A":
        return [("A", GAP + row.text)]
    if row.kind == "D":
        return [("D", row.text), ("Dsub", row.sub or "")]
    return [("L", row.text)]


def clip_starts(name: str, draft: Draft, idx: Index, rows: list[Row]) -> list[tuple[int, int]]:
    """(clip index, timeline start) of each row."""
    clips = next(tracks(draft, "video"))["segments"]
    names = [os.path.basename(idx[s["material_id"]].material["path"]) for s in clips]
    unknown = [r.clip for r in rows if isinstance(r.clip, str) and r.clip not in names]
    if unknown:
        sys.exit(f"clip {unknown[0]} not in {name}")
    found = [r.clip if isinstance(r.clip, int) else names.index(r.clip) for r in rows]
    return [(i, start(clips[i])) for i in found]


def find_lanes(draft: Draft, idx: Index) -> dict[str, Track]:
    lanes: dict[str, Track] = {}
    for t in tracks(draft, "text"):
        lane = lane_of(idx, t) if t["segments"] else None
        if lane:
            lanes.setdefault(lane, t)
    return lanes


def make_caption(draft: Draft, donor: Donor, kind: str, text: str, span: tuple[int, int]) -> Segment:
    seg, material = clone(donor.captions[kind][1], donor.idx, draft)
    (set_title if STYLES[kind].lane == "title" else set_text)(material, text)
    place(seg, *span)
    return seg


def new_lane(draft: Draft, donor: Donor, lane: str) -> Track:
    template = next(donor.captions[kind][0] for kind, style in STYLES.items() if style.lane == lane)
    track: Track = {**copy.deepcopy(template), "id": new_id(), "segments": []}
    draft["tracks"].append(track)
    return track


def add_to_lanes(draft: Draft, donor: Donor, lanes: dict[str, Track], added: dict[str, list[Segment]]) -> None:
    top = max((s.get("track_render_index", 0) for t in draft["tracks"] for s in t["segments"]), default=0)
    for lane, segs in added.items():
        if not segs:
            continue
        if lane in lanes:
            track = lanes[lane]
            layer = track["segments"][0].get("track_render_index", 0)
        else:
            track = new_lane(draft, donor, lane)
            top += 1
            layer = top
        for s in segs:
            s["track_render_index"] = layer
            add_segment(track, s)


def main(name: str, plan: str, *, apply: bool) -> None:
    donor = load_donor()
    draft, _ = load(name)
    idx = index(draft)
    rows = [Row(*r) for r in read_json(plan)]
    clips = clip_starts(name, draft, idx, rows)
    lanes = find_lanes(draft, idx)
    existing = {(text_of(idx, s), start(s)) for t in lanes.values() for s in t["segments"]}
    added: dict[str, list[Segment]] = {style.lane: [] for style in STYLES.values()}
    skipped = 0
    for i, (row, (clip, at)) in enumerate(zip(rows, clips)):
        captions = captions_of(row)
        if (captions[0][1], at) in existing:
            skipped += 1
            continue
        style = STYLES[row.kind]
        following = [b for r, (_, b) in zip(rows[i + 1 :], clips[i + 1 :]) if STYLES[r.kind].lane == style.lane]
        until = min([at + int(style.seconds * S), *following[:1]])
        for kind, text in captions:
            added[STYLES[kind].lane].append(make_caption(draft, donor, kind, text, (at, until)))
        minutes, seconds = divmod(at / S, 60)
        print(
            f"{clip:4d} {int(minutes):3d}:{seconds:04.1f} {row.kind} {row.text!r}"
            + (f" / {row.sub}" if row.sub else "")
        )
    add_to_lanes(draft, donor, lanes, added)
    assert refs_ok(draft)
    print(f"{name}: +{sum(map(len, added.values()))} text segments ({skipped} already there)")
    if apply:
        commit(name, draft)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], apply="--apply" in sys.argv)
