"""insert_media.py "<draft>" plan.json [--apply] — insert rendered MP4s (maps, rating cards…) into the main video track,
rippling everything at/after each insert point later. plan.json:
  [{"file": "/abs/clip.mp4", "before_text": "Day 2"},           insert where that text card starts
   {"file": "...", "after_text": "Atomix\\n\\n\\n\\nNoMad"},        insert where that stop's section ends
                                                                (= start of the next stop title)
   {"file": "...", "at": 15.0}]                                 or an explicit timeline second
  optional "drop_text": true on a before_text item removes that text card (and a Day card's sub-line) —
  used when the inserted map already shows "Day N".
Inserts are processed from the end of the timeline backwards so earlier anchors don't move."""

from __future__ import annotations

import sys
from typing import TypedDict, Union

from draftlib import (
    S, Draft, Index, Segment, add_footage, add_segment, commit, end, index, load, near, probe, read_json, refs_ok,
    segments, start, text_of, tracks,
)  # fmt: skip


class At(TypedDict):
    file: str
    at: float


class AfterText(TypedDict):
    file: str
    after_text: str


class BeforeTextRequired(TypedDict):
    file: str
    before_text: str


class BeforeText(BeforeTextRequired, total=False):
    drop_text: bool


Insert = Union[At, AfterText, BeforeText]


def card_start(draft: Draft, idx: Index, text: str) -> int:
    for s in segments(draft, "text"):
        if text_of(idx, s) == text:
            return start(s)
    sys.exit(f"text not found: {text!r}")


def anchor(draft: Draft, idx: Index, item: Insert) -> int:
    if "at" in item:
        return int(item["at"] * S)
    if "before_text" in item:
        return card_start(draft, idx, item["before_text"])
    stop = card_start(draft, idx, item["after_text"])
    captions = ((start(s), text_of(idx, s) or "") for s in segments(draft, "text"))
    later = [at for at, text in captions if at > stop and "\n\n\n\n" in text and not text.startswith("\n")]
    return min(later, default=draft["duration"])


def drop_card(draft: Draft, idx: Index, text: str, at: int) -> None:
    def dropped(s: Segment) -> bool:
        found = text_of(idx, s)
        return start(s) == at and bool(found) and (found == text or near(s["clip"]["transform"]["y"], -0.2927))

    for track in tracks(draft, "text"):
        track["segments"] = [s for s in track["segments"] if not dropped(s)]


def insert(draft: Draft, idx: Index, item: Insert, wanted: int) -> None:
    video = next(tracks(draft, "video"))
    cuts = [start(s) for s in video["segments"]] + [draft["duration"]]
    at = min(cuts, key=lambda cut: abs(cut - wanted))
    if "before_text" in item and item.get("drop_text"):
        drop_card(draft, idx, item["before_text"], at)
    footage = probe(item["file"])
    new = add_footage(draft, idx, video["segments"][0], footage, at)
    for s in (s for t in draft["tracks"] for s in t["segments"] if start(s) >= at):
        s["target_timerange"]["start"] += footage.duration
    new["volume"], new["speed"] = 0.0, 1.0
    new["clip"] = {**new["clip"], "scale": {"x": 1.0, "y": 1.0}, "transform": {"x": 0.0, "y": 0.0}}
    add_segment(video, new)
    draft["duration"] += footage.duration
    print(f"{at / S:8.1f}s  +{footage.duration / S:4.1f}s  {item['file'].rsplit('/', 1)[-1]}")


def main(name: str, plan: list[Insert], *, apply: bool) -> None:
    draft, _ = load(name)
    idx = index(draft)
    anchored = [(anchor(draft, idx, item), item) for item in plan]
    for at, item in sorted(anchored, key=lambda pair: pair[0])[::-1]:
        insert(draft, idx, item, at)
    for track in draft["tracks"]:
        track["segments"] = [s for s in track["segments"] if end(s) > start(s)]
    assert refs_ok(draft)
    print(f"{name}: now {draft['duration'] / S / 60:.1f} min")
    if apply:
        commit(name, draft)


if __name__ == "__main__":
    main(sys.argv[1], read_json(sys.argv[2]), apply="--apply" in sys.argv)
