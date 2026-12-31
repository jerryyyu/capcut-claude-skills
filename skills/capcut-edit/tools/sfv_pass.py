"""Standard SFV pass: trim each clip to 1.5 s, mute, Bennetts800 grade, title stack,
dish labels, rating. Small text = 13; title size + stack spacing from draftlib rules.

usage: sfv_pass.py jobs.json [--apply]
jobs.json = [{"draft": "1102 (5)", "title": "Huong\\nXuan", "above": "Vietnamese",
              "under": "Jackson Heights NYC", "labels": [[4, "iced coffee"], [8, "spring rolls"]],
              "stars": 2}]          # labels = [clip index, text]; stars null/0 = no rating
Optional per job: "tsize" (override 35/45), "clip": seconds (default 1.5), "durs": per-clip seconds (overrides clip),
"starts": per-clip in-points in seconds (default 0),
"keep": true = leave clip cuts exactly as they are (only mute, grade and add text).
Labels start at the dish's FIRST appearance and run until the next label (or the rating)."""

from __future__ import annotations

import sys
from typing import TypedDict

from draftlib import (
    S, SMALL, STARS, Draft, Index, Segment, Track, clone, commit, end, index, load, new_id, place, read_json,
    segments, set_size, set_text, stack_y, start, text_of, title_size, tracks,
)  # fmt: skip

GRADE_DONOR = "0730"  # adjust track + LUT
CAPTION_DONOR = "1001 (2)"  # RailroadGCC presets, found by their text
CAPTIONS = {
    "title": "Forsythia",
    "label": "agnolotti",
    "above": "Pasta",
    "under": "Lower East Side NYC",
    "rating": STARS[2],
}


class Required(TypedDict):
    draft: str
    title: str
    labels: list[tuple[int, str]]


class Job(Required, total=False):
    above: str
    under: str
    stars: int | None
    tsize: int
    clip: float
    durs: list[float]
    starts: list[float]
    keep: bool
    folder: str  # lfv_to_sfv.py only


def trim(job: Job, draft: Draft) -> list[Segment]:
    clips = next(tracks(draft, "video"))["segments"]
    idx = index(draft)
    default = job.get("clip", 1.5)
    lengths = job.get("durs") or [default] * len(clips)
    starts = job.get("starts") or [0] * len(clips)
    at = 0
    for i, clip in enumerate(clips):
        clip["volume"] = 0.0
        if not job.get("keep"):
            begin = int(starts[i] * S)
            footage = idx[clip["material_id"]].material.get("duration") or begin + int(default * S)
            length = min(int(lengths[i] * S), footage - begin)
            clip["source_timerange"] = {"start": begin, "duration": length}
            clip["target_timerange"] = {"start": at, "duration": length}
            at += length
    draft["duration"] = end(clips[-1])
    return clips


def grade(draft: Draft) -> None:
    donor, _ = load(GRADE_DONOR)
    track = next(tracks(donor, "adjust"))
    track["segments"] = [clone(track["segments"][0], index(donor), draft)[0]]
    place(track["segments"][0], 0, draft["duration"])
    draft["tracks"].append(track)


class Captions:
    """Makes captions for one draft from the donor draft's styles."""

    def __init__(self, draft: Draft) -> None:
        donor, _ = load(CAPTION_DONOR)
        self.draft = draft
        self.idx: Index = index(donor)
        by_text = {text_of(self.idx, s): s for s in segments(donor, "text")}
        self.styles = {kind: by_text[text] for kind, text in CAPTIONS.items()}

    def make(self, kind: str, text: str, span: tuple[int, int], size: int, y: float) -> Segment:
        seg, material = clone(self.styles[kind], self.idx, self.draft)
        set_text(material, text)
        set_size(material, size)
        place(seg, *span)
        seg["clip"]["transform"]["y"] = y
        return seg


def text_track(segs: list[Segment], layer: int) -> Track:
    for s in segs:
        s["track_render_index"] = layer
    return {
        "id": new_id(), "type": "text", "flag": 0, "attribute": 0, "name": "", "is_default_name": True,
        "segments": segs,
    }  # fmt: skip


def run(job: Job, *, apply: bool) -> None:
    name, title = job["draft"], job["title"]
    draft, _ = load(name)
    if any(t["type"] in {"text", "adjust"} for t in draft["tracks"]):
        print(name, ": already has text/adjust — skipped")
        return
    clips = trim(job, draft)
    grade(draft)
    captions = Captions(draft)
    total = draft["duration"]
    rating = STARS.get(job.get("stars") or 0)
    rate_at = start(clips[-1]) if rating else total
    size = job.get("tsize") or title_size(title)
    above_y, under_y = stack_y(title, size)
    opening = (0, start(clips[1]) if len(clips) > 1 else total)
    labels = sorted((start(clips[i]), text) for i, text in job["labels"])
    ends = [at for at, _ in labels[1:]] + [rate_at]

    lanes = [
        [captions.make("title", title, opening, size, 0.0)]
        + [captions.make("label", text, (at, until), SMALL, -0.697) for (at, text), until in zip(labels, ends)]
    ]
    if rating:
        lanes.append([captions.make("rating", rating, (rate_at, total), SMALL, 0.169)])
    around = (("above", job.get("above"), above_y), ("under", job.get("under"), under_y))
    lanes += [[captions.make(kind, text, opening, SMALL, y)] for kind, text, y in around if text]
    top = max(s.get("track_render_index", 0) for t in draft["tracks"] for s in t["segments"])
    draft["tracks"] += [text_track(lane, top + 1 + i) for i, lane in enumerate(lanes)]

    summary = [f"{name}: {len(clips)} clips {total / S:.1f}s", f"title {title!r} {size} stack {above_y}/{under_y}"]
    summary += [f"{at / S:.1f} {text!r}" for at, text in labels]
    summary += [f"rating {rate_at / S:.1f}"] if rating else []
    print(" | ".join(summary))
    if apply:
        commit(name, draft)


if __name__ == "__main__":
    for entry in read_json(sys.argv[1]):
        run(entry, apply="--apply" in sys.argv)
