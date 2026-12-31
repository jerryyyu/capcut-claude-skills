"""vo_speed.py "<draft>" [--to 1.1] [--outro-song "<donor draft>" "<song name>"] [--apply]
Slows every recorded VO line to the target speed and stretches the timeline under each line by the same ratio (nothing
is stretched between lines), so words stay on the same picture, pauses keep their length and lines can't overlap. Lines
already at or below the target speed are left alone.
Picture: each clip keeps its own speed and gets longer from spare footage (tail, then head). A clip with none left
borrows from its neighbours: cuts may drift up to --drift frames from the ideal spot (labels on that cut move along).
Slowing is the last resort. Chosen by a small DP.
Text, photos, adjust layers and songs follow the same time map; clicks keep their lead on the song change.
--outro-song: if the LAST song runs out of music, switch to that song (cloned from donor) at the latest rendered
closing card (Rating/Outro) the old song can still reach."""

from __future__ import annotations

import argparse
import bisect
import os
import re
import shutil
import sys
import time
from collections import Counter
from typing import NamedTuple

from draftlib import (
    BACKUPS, ROOT, S, Draft, Index, Material, Segment, Track, clone, end, index, load, near, read_json, refs_of,
    refs_ok, require_closed, save, segments, start, tracks,
)  # fmt: skip

FRAME = S / 30
CAMERA = ("DJI", "IMG")  # file names of raw footage; anything else is a rendered card
MISSING: Material = {}  # pyright: ignore[reportAssignmentType] - a segment whose material is gone


def to_frame(us: float) -> int:
    return round(round(us * 30 / S) * S / 30)


def frames(us: float) -> int:
    return round(us / FRAME)


def length(seg: Segment) -> int:
    return seg["target_timerange"]["duration"]


def speed_of(seg: Segment) -> float:
    return seg.get("speed") or 1


class TimeMap:
    """Old time -> new time: straight lines between the points, unstretched after the last."""

    def __init__(self) -> None:
        self.old: list[float] = [0]
        self.new: list[float] = [0]

    def stretch(self, begin: float, until: float, duration: float) -> float:
        """Give begin..until this duration, after an unstretched gap. Returns its new start."""
        if begin > self.old[-1]:
            self.new.append(self.new[-1] + begin - self.old[-1])
            self.old.append(begin)
        self.old.append(until)
        self.new.append(self.new[-1] + duration)
        return self.new[-2]

    def __call__(self, x: float) -> float:
        i = max(0, bisect.bisect_right(self.old, x) - 1)
        if i == len(self.old) - 1:
            return self.new[-1] + x - self.old[-1]
        slope = (self.new[i + 1] - self.new[i]) / (self.old[i + 1] - self.old[i])
        return self.new[i] + (x - self.old[i]) * slope


class Want(NamedTuple):
    """What a main-track clip had before the stretch."""

    speed: float
    length: float


class Edit:
    """One draft being re-timed."""

    def __init__(self, source: str) -> None:
        self.draft: Draft = load(source)[0]
        self.idx: Index = index(self.draft)
        self.video: Track = next(tracks(self.draft, "video"))
        audio = sorted(segments(self.draft, "audio"), key=start)
        self.voice = [s for s in audio if self.material(s).get("type") == "record"]
        self.music = [s for s in audio if self.material(s).get("type") == "music"]
        self.want: dict[str, Want] = {}  # by segment id

    def material(self, seg: Segment) -> Material:
        entry = self.idx.get(seg["material_id"])
        return entry.material if entry else MISSING

    def file(self, seg: Segment) -> str:
        return os.path.basename(self.material(seg)["path"])

    def is_photo(self, seg: Segment) -> bool:
        return self.material(seg).get("type") == "photo"

    def set_speed(self, seg: Segment, speed: float) -> None:
        seg["speed"] = speed
        for r in refs_of(seg):
            if r in self.idx and self.idx[r].category == "speeds":
                self.idx[r].material["speed"] = speed
                self.idx[r].material["curve_speed"] = None


def require_unedited(name: str, expected: str) -> None:
    """Stop if the live draft no longer matches expected (the creator edited it)."""

    def signature(draft: Draft) -> list[tuple[str, tuple[float, float, float]]]:
        idx = index(draft)
        rows: list[tuple[str, tuple[float, float, float]]] = []
        for s in (s for t in draft["tracks"] for s in t["segments"]):
            m = idx[s["material_id"]].material if s["material_id"] in idx else MISSING
            what = m.get("content") or os.path.basename(m.get("path") or "")
            rows.append((what, (start(s) / 2e4, length(s) / 2e4, s.get("volume", 1) * 10)))
        return rows

    old, live = signature(read_json(expected)), signature(load(name)[0])
    same = len(old) == len(live) and all(
        a == b and all(abs(p - q) <= 1 for p, q in zip(x, y)) for (a, x), (b, y) in zip(old, live)
    )
    if not same:
        sys.exit(f"{name} was edited since; not rebuilding")
    print("live draft unedited, rebuilding from snapshot")


def undo_slow_first(edit: Edit, lines: list[Segment], log_path: str, was: float) -> None:
    """Recover each main clip's speed from before the slow-first run by undoing the time map over its slot."""
    log = {name: float(v) for name, v in re.findall(r"'(\S+\.\w+) ([\d.]+)->", read_json(log_path)["out"])}
    before = TimeMap()
    for s in lines:
        before.stretch(start(s), end(s), s["source_timerange"]["duration"] / was)
    undone = 0
    for s in edit.video["segments"]:
        if edit.is_photo(s):
            continue
        source, now = s["source_timerange"], speed_of(s)
        old_length = before(end(s)) - before(start(s))
        ratio = now * length(s) / old_length
        tail = edit.material(s)["duration"] - source["start"] - source["duration"]
        speed = now
        if now < 0.997 and length(s) - old_length > 1000:
            if near(ratio, 1, 0.016):
                speed = 1.0
            elif now < 0.855:
                speed = log.get(edit.file(s)[-10:], now)
            elif tail < (length(s) - old_length) * ratio:
                speed = round(ratio, 2)
        edit.want[s["id"]] = Want(speed, source["duration"] / speed)
        if speed != now:
            undone += 1
            edit.set_speed(s, speed)
    print(f"{undone} slowed clips put back to their own speed before re-fitting")


def follow_map(edit: Edit, warp: TimeMap, skip: set[str]) -> list[int]:
    """Move everything but the re-timed lines (skip). Returns the new starts of rendered cards."""
    cards: list[int] = []
    changes = [(start(s), to_frame(warp(start(s)))) for s in edit.music]
    moving = [(t, s) for t in edit.draft["tracks"] for s in t["segments"] if s["id"] not in skip]
    for track, s in moving:
        before, begin, until = length(s), to_frame(warp(start(s))), to_frame(warp(end(s)))
        if track["type"] == "audio" and edit.material(s).get("type") != "music":  # clicks / sfx
            old, new = min(changes, key=lambda c, s=s: abs(c[0] - start(s)), default=(start(s), begin))
            s["target_timerange"]["start"] = new + start(s) - old if near(old, start(s), S) else begin
            continue
        s["target_timerange"] = {"start": begin, "duration": until - begin}
        if track["type"] == "video":
            if start(track["segments"][0]) == 0 and not edit.file(s).startswith(CAMERA):
                cards.append(begin)
            stretch_picture(edit, track, s, before)
        elif s.get("source_timerange"):
            speed = speed_of(s) if track["type"] == "audio" else 1
            s["source_timerange"]["duration"] = round((until - begin) * speed)
    return cards


def stretch_picture(edit: Edit, track: Track, seg: Segment, before: int) -> None:
    source = seg["source_timerange"]
    if edit.is_photo(seg):
        source["duration"] = length(seg)
    elif track is edit.video:  # fit_picture does these
        edit.want[seg["id"]] = Want(speed_of(seg), before)
    elif length(seg) > before + 1:
        edit.set_speed(seg, source["duration"] / length(seg))


def song_overrun(edit: Edit, song: Segment) -> int:
    source = song["source_timerange"]
    return source["start"] + source["duration"] - edit.material(song)["duration"]


def cut_song(song: Segment, until: int) -> None:
    song["source_timerange"]["duration"] -= end(song) - until
    song["target_timerange"]["duration"] -= end(song) - until


def fix_short_songs(edit: Edit, cards: list[int], outro_song: list[str]) -> None:
    for song in edit.music:
        over = song_overrun(edit, song)
        if over <= 0:
            continue
        name = edit.material(song)["name"]
        print(f"song {name} at {start(song) / S:.1f}s is {over / S:.1f}s too short for its section")
        if start_next_early(edit, song, over):
            continue
        room = start(song) + edit.material(song)["duration"] - song["source_timerange"]["start"]
        reachable = [c for c in cards if start(song) + 30 * S < c <= room]
        if song is not edit.music[-1] or not outro_song or not reachable:
            sys.exit("needs a decision")
        switch_to_outro(edit, song, max(reachable), outro_song)


def start_next_early(edit: Edit, song: Segment, over: int) -> bool:
    """Let the next song cover the shortfall, if it has the music and no click marks the change."""
    following = next((q for q in edit.music if q is not song and near(start(q), end(song), S)), None)
    if following is None or song_overrun(edit, following) + over > 0:
        return False
    sounds = (s for s in segments(edit.draft, "audio") if edit.material(s).get("type") == "sound")
    if any(near(start(s), start(following), S) for s in sounds):
        return False
    old_end = end(song)
    cut_song(song, to_frame(old_end - over - 17_000))
    early = old_end - end(song)
    following["target_timerange"]["start"] -= early
    following["target_timerange"]["duration"] += early
    following["source_timerange"]["duration"] += early
    name, at = edit.material(following)["name"], start(following) / S
    print(f"  -> next song ({name}) starts {early / S:.1f}s earlier, at {at:.1f}s")
    return True


def switch_to_outro(edit: Edit, song: Segment, card: int, outro_song: list[str]) -> None:
    donor_name, title = outro_song
    donor, _ = load(donor_name)
    donor_idx = index(donor)
    template = next(s for s in segments(donor, "audio") if donor_idx[s["material_id"]].material.get("name") == title)
    outro, material = clone(template, donor_idx, edit.draft)
    duration = end(song) - card
    assert duration <= material["duration"], "outro song too short"
    cut_song(song, card)
    outro["source_timerange"] = {"start": 0, "duration": duration}
    outro["target_timerange"] = {"start": card, "duration": duration}
    outro["volume"] = 0.31622776
    outro["track_render_index"] = song.get("track_render_index", 0)
    if not os.path.exists(material["path"]):
        print("  !! song file path:", material["path"])
    next(t for t in edit.draft["tracks"] if any(s is song for s in t["segments"]))["segments"].append(outro)
    for track in tracks(edit.draft, "audio"):
        old = next((s for s in track["segments"] if "click" in edit.material(s).get("name", "").lower()), None)
        if old:
            click, _ = clone(old, edit.idx, edit.draft)
            click["target_timerange"]["start"] = card - 300_000
            track["segments"].append(click)
            break
    edit.idx = index(edit.draft)
    print(f"  -> {title} from the closing card at {card / S:.1f}s for {duration / S:.1f}s, with a click")


def longest(edit: Edit, seg: Segment) -> int:
    """Frames a clip can fill at its own speed from the footage it has."""
    if edit.is_photo(seg):
        return 10**6
    want, footage = edit.want[seg["id"]], edit.material(seg)["duration"]
    camera = edit.file(seg).startswith(CAMERA)
    spare = footage - 34_000 if camera else footage - seg["source_timerange"]["start"]
    return max(int(spare / want.speed / FRAME + 1e-6), frames(want.length))


def slowing_cost(over: float, speed: float) -> float:
    """over = how much longer than its footage a clip is; already slow clips cost double."""
    if over <= 1e-9:
        return 0
    return (1 + 10 * over + 600 * max(0, over - 0.09) ** 2) * (2 if speed < 0.95 else 1)


def choose_drift(edit: Edit, cuts: list[int], drift: int) -> list[int]:
    """Frames to move each cut by, for the least drift and slowing. Cuts on song changes and long holds stay."""
    walls = {frames(start(s)) for s in edit.music}
    clips = edit.video["segments"]
    best: dict[int, tuple[float, list[int]]] = {0: (0, [0])}  # drift of the last cut -> (cost, path)
    for i, s in enumerate(clips):
        ideal = cuts[i + 1] - cuts[i]
        want = edit.want.get(s["id"], Want(1, length(s)))
        most = longest(edit, s)
        held = near(ideal, frames(want.length), 1) and ideal > 90
        fixed = held or i + 1 == len(clips) or cuts[i + 1] in walls
        reached: dict[int, tuple[float, list[int]]] = {}
        for d in [0] if fixed else range(-drift, drift + 1):
            options = [
                (cost + d * d * 0.002 + slowing_cost(new / most - 1, want.speed) + max(0, new - ideal) * 0.002, path)
                for previous, (cost, path) in best.items()
                if (new := ideal + d - previous) >= max(3, 0.6 * ideal)
            ]
            if options:
                cost, path = min(options, key=lambda option: option[0])
                reached[d] = (cost, [*path, d])
        best = reached
    return min(best.values(), key=lambda option: option[0])[1]


def fit_clip(edit: Edit, seg: Segment) -> str:
    """Fill the clip's new slot: from spare footage if there is any, else by slowing it."""
    source, new = seg["source_timerange"], length(seg)
    if edit.is_photo(seg):
        source["duration"] = new
        return "photo"
    want, footage = edit.want[seg["id"]], edit.material(seg)["duration"]
    need = round(new * want.speed)
    if near(new, want.length, 40_001) and need > footage:  # same length as before (sub-frame rounding)
        return "kept"
    if need > footage:
        seg["source_timerange"] = {"start": 0, "duration": footage}
        edit.set_speed(seg, footage / new)
        return "slowed"
    if need <= source["duration"] + 40_000 and source["start"] + need <= footage:
        source["duration"] = need
        return "kept"
    seg["source_timerange"] = {"start": min(source["start"], footage - need), "duration": need}
    return "extended"


def fit_picture(edit: Edit, drift: int) -> None:
    clips = edit.video["segments"]
    cuts = [frames(start(s)) for s in clips] + [frames(end(clips[-1]))]
    moves = choose_drift(edit, cuts, drift)
    at = [round((cut + d) * FRAME) for cut, d in zip(cuts, moves)]
    count: Counter[str] = Counter()
    slowed: list[str] = []
    for s, begin, until in zip(clips, at, at[1:]):
        s["target_timerange"] = {"start": begin, "duration": until - begin}
        result = fit_clip(edit, s)
        count[result] += 1
        if result == "slowed":
            slowed.append(f"{edit.file(s)[-10:]} {edit.want[s['id']].speed:.2f}->{s['speed']:.2f}")
    move_layers(edit, dict(zip(cuts, at)))
    print(
        f"clips: {count['kept']} unchanged, {count['extended']} extended with spare footage, "
        f"{count['slowed']} slowed {slowed}"
    )
    print(f"cuts moved off the ideal spot: {sum(d != 0 for d in moves)}, biggest {max(map(abs, moves)) / 30:.2f}s")


def move_layers(edit: Edit, cuts: dict[int, int]) -> None:
    """Text and overlays that started or ended on a cut stay on it."""

    def snap(x: int) -> int:
        cut = min(cuts, key=lambda c: abs(c - frames(x)))
        return cuts[cut] if abs(cut - frames(x)) <= 2 else x

    for track in edit.draft["tracks"]:
        if track is edit.video or track["type"] == "audio":
            continue
        reached = 0
        for s in sorted(track["segments"], key=start):
            begin = max(snap(start(s)), reached)
            reached = max(snap(end(s)), begin + 300_000)
            s["target_timerange"] = {"start": begin, "duration": reached - begin}
            if s.get("source_timerange"):
                s["source_timerange"]["duration"] = reached - begin


def check(edit: Edit, lines: list[Segment], old_pauses: list[int]) -> None:
    overlaps = 0
    for track in edit.draft["tracks"]:
        track["segments"].sort(key=start)
        for p, q in zip(track["segments"], track["segments"][1:]):
            if start(q) - end(p) < -1000:
                overlaps += 1
                print("OVERLAP", track["type"], end(p) / S, (start(q) - end(p)) / S)
    clips = edit.video["segments"]
    gaps = sum(abs(start(q) - end(p)) > 1000 for p, q in zip(clips, clips[1:]))
    new_pauses = pauses(lines)
    changed = max(abs(x - y) for x, y in zip(old_pauses, new_pauses)) / S
    shortest = min(new_pauses[1:], default=0) / S
    resolved = refs_ok(edit.draft)
    print(
        f"pause change max {changed:.3f}s, smallest pause {shortest:.2f}s; "
        f"overlaps {overlaps}, main-track gaps {gaps}, refs {resolved}"
    )
    print("tight songs:", [(edit.material(s)["name"], round(-song_overrun(edit, s) / S, 1)) for s in edit.music])
    assert not overlaps
    assert not gaps
    assert resolved


def pauses(lines: list[Segment]) -> list[int]:
    return [start(lines[0])] + [start(q) - end(p) for p, q in zip(lines, lines[1:])]


def arguments() -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--to", type=float, default=1.1)
    ap.add_argument("--outro-song", nargs=2, default=[])
    ap.add_argument("--drift", type=int, default=18)
    ap.add_argument("--from-snapshot", help="rebuild the draft from this untouched snapshot folder")
    ap.add_argument("--expect", help="with --from-snapshot: JSON the live draft must still match, else stop")
    ap.add_argument(
        "--refit",
        help="draft already at target speed but fitted by the old slow-first version: give that run's "
        "queue/done JSON; only re-fits the picture (keeps hand edits)",
    )
    ap.add_argument("--was", type=float, default=1.2)
    ap.add_argument("--apply", action="store_true")
    return ap.parse_args()


def main() -> None:
    o = arguments()
    if o.apply:
        require_closed()
    if o.from_snapshot:
        require_unedited(o.draft, o.expect)
    edit = Edit(o.from_snapshot or o.draft)
    old_duration = edit.draft["duration"]
    lines = [s for s in edit.voice if o.refit or speed_of(s) > o.to + 0.005]
    if not lines:
        sys.exit("VO already at target speed")
    for p, q in zip(lines, lines[1:]):
        assert start(q) >= end(p) - 40_000, f"VO already overlaps at {start(q) / S:.2f}"
    old_pauses = [max(0, pause) for pause in pauses(lines)]

    if o.refit:
        undo_slow_first(edit, lines, o.refit, o.was)
    else:
        retime(edit, lines, o.to, o.outro_song)
    print(
        f"{o.draft}: {len(lines)} VO lines -> {o.to}x; {old_duration / S / 60:.2f} -> "
        f"{edit.draft['duration'] / S / 60:.2f} min (+{(edit.draft['duration'] - old_duration) / S:.0f}s)"
    )
    fit_picture(edit, o.drift)
    check(edit, lines, old_pauses)
    if o.apply:
        snapshot = f"{BACKUPS}/{o.draft}.snapshot-{time.strftime('%m%d-%H%M%S')}"
        shutil.copytree(f"{ROOT}/{o.draft}", snapshot, symlinks=True, ignore=shutil.ignore_patterns("assets"))
        save(o.draft, edit.draft, edit.draft["duration"])
        print("saved")


def retime(edit: Edit, lines: list[Segment], speed: float, outro_song: list[str]) -> None:
    warp = TimeMap()
    placed: list[tuple[Segment, float, int]] = []
    reached = 0
    for s in lines:
        duration = to_frame(s["source_timerange"]["duration"] / speed)
        placed.append((s, warp.stretch(max(start(s), reached), end(s), duration), duration))
        reached = end(s)
    cards = follow_map(edit, warp, {s["id"] for s in lines})
    for s, at, duration in placed:
        s["target_timerange"] = {"start": to_frame(at), "duration": duration}
        edit.set_speed(s, speed)
    edit.draft["duration"] = to_frame(warp(edit.draft["duration"]))
    fix_short_songs(edit, cards, outro_song)


if __name__ == "__main__":
    main()
