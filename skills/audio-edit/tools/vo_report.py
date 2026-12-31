#!/usr/bin/env python3
"""vo_report.py "<draft>" [--from S] [--to S] [--wav out.wav]   gaps, levels and speed of every VO line + music check
vo_report.py "<draft>" --raw <recording.aac>                 speech spans in one recording (where to cut)
Read-only: never writes to the draft. --wav renders the trimmed VO in place on the timeline, for tools/transcribe."""

from __future__ import annotations

import argparse
import array
import functools
import math
import os
import statistics
import subprocess
import sys
import wave
from typing import TYPE_CHECKING, NamedTuple

sys.path.insert(0, os.path.expanduser("~/.claude/skills/capcut-edit/tools"))
from draftlib import BANNED_MUSIC, ROOT, S, Index, Segment, end, index, load, segments, start

RATE = 16000
FRAME = RATE // 20  # loudness is measured per 50 ms
CACHE = os.path.expanduser("~/.cache/vo-level")
BANNED_NAMES = ("Soul Instrumental Music", "Instrumental Inspirational Piano Background")
TIGHT, LONG = 0.30, 1.5  # seconds between lines
PAUSE = 6  # frames of silence that end a speech span

if TYPE_CHECKING:
    Samples = array.array[int]


class Line(NamedTuple):
    seg: Segment
    samples: Samples
    level: float | None  # dB as heard; None when the clip is too short to measure


@functools.cache
def samples_of(draft: str, file: str) -> Samples:
    wav = f"{CACHE}/{file}.wav"
    if not os.path.exists(wav):
        os.makedirs(CACHE, exist_ok=True)
        source = f"{ROOT}/{draft}/audio_record/{file}"
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{RATE}", "-c", "1", source, wav], check=True)
    samples = array.array("h")
    with wave.open(wav) as w:
        samples.frombytes(w.readframes(w.getnframes()))
    return samples


def decibels(power: float) -> float:
    return 10 * math.log10(power)


def loudness(samples: Samples) -> list[float]:
    """dB of each frame."""
    chunks = (samples[i : i + FRAME] for i in range(0, len(samples) - FRAME, FRAME))
    return [decibels(max(sum(v * v for v in c) / FRAME / 32768**2, 1e-10)) for c in chunks]


def speech_level(samples: Samples) -> float | None:
    """Mean loudness of the frames within 25 dB of the loudest."""
    levels = loudness(samples)
    if not levels:
        return None
    speech = [v for v in levels if v > max(levels) - 25]
    return decibels(sum(10 ** (v / 10) for v in speech) / len(speech))


def print_speech_spans(samples: Samples) -> None:
    levels = loudness(samples)
    quiet = sorted(levels)[int(len(levels) * 0.95)] - 28
    spans: list[list[int]] = []
    for i in (i for i, v in enumerate(levels) if v > quiet):
        if spans and i - spans[-1][1] < PAUSE:
            spans[-1][1] = i + 1
        else:
            spans.append([i, i + 1])
    spoken = [(a / 20, b / 20) for a, b in spans if b - a >= 3]
    pauses = [f"   pause {q[0] - p[1]:.2f}s" for p, q in zip(spoken, spoken[1:])] + [""]
    for (a, b), pause in zip(spoken, pauses):
        print(f"{a:7.2f}-{b:7.2f}  speech {b - a:5.2f}s{pause}")


def gain(seg: Segment) -> float:
    return 20 * math.log10(max(seg.get("volume", 1), 1e-4))


def measure(draft: str, idx: Index, seg: Segment) -> Line:
    source = seg["source_timerange"]
    begin, until = source["start"] / S, (source["start"] + source["duration"]) / S
    file = os.path.basename(idx[seg["material_id"]].material["path"])
    used = samples_of(draft, file)[int(begin * RATE) : int(until * RATE)]
    level = speech_level(used)
    return Line(seg, used, None if level is None else level + gain(seg))


def gap_note(gap: float) -> list[str]:
    if gap < -0.001:
        return ["OVERLAP"]
    if gap < TIGHT - 0.005:
        return ["tight"]
    return ["long"] if gap > LONG else []


def print_lines(lines: list[Line]) -> None:
    def measurable(line: Line) -> bool:
        return line.level is not None and line.seg["source_timerange"]["duration"] > 2 * S

    levels = [x.level for x in lines if x.level is not None]
    usual = statistics.median([x.level for x in lines if x.level is not None and measurable(x)] or levels)
    flagged = 0
    gaps = [(start(q.seg) - end(p.seg)) / S for p, q in zip(lines, lines[1:])]
    for line, gap in zip(lines, [*gaps, None]):
        s = line.seg
        notes = [] if gap is None else gap_note(gap)
        if line.level is not None and measurable(line) and abs(line.level - usual) > 2:
            notes.append(f"level {line.level - usual:+.1f} dB")
        flagged += bool(notes)
        shown = "" if gap is None else f"{gap:5.2f}"
        timing = f"{start(s) / S:8.2f}-{end(s) / S:8.2f}  {s.get('speed') or 1:.2f}x  vol {s.get('volume', 1):5.2f}"
        print(f"{timing}  gap {shown}  {', '.join(notes)}")
    speeds = sorted({round(x.seg.get("speed") or 1, 2) for x in lines})
    print(f"\n{len(lines)} lines, {flagged} flagged; speeds {speeds}; median level {usual:.1f} dB")


def print_music(idx: Index, songs: list[Segment]) -> None:
    for s in songs:
        song = idx[s["material_id"]].material
        name = song.get("name") or ""
        banned = str(song.get("music_id")) in BANNED_MUSIC or name in BANNED_NAMES
        mark = "  ** BANNED **" if banned else ""
        print(f"music {start(s) / S:8.2f}-{end(s) / S:8.2f}  {gain(s):6.1f} dB  {name}{mark}")


def render(lines: list[Line], path: str, seconds: float) -> None:
    mix = array.array("f", [0]) * int(seconds * RATE)
    for s, samples, _ in lines:
        at, volume, speed = int(start(s) / S * RATE), s.get("volume", 1), s.get("speed") or 1
        for i in range(min(int(len(samples) / speed), len(mix) - at)):
            mix[at + i] += samples[int(i * speed)] * volume
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(array.array("h", [int(max(-32000, min(32000, v))) for v in mix]).tobytes())
    print("wrote", path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--from", dest="first", type=float, default=0)
    ap.add_argument("--to", dest="last", type=float, default=1e9)
    ap.add_argument("--wav")
    ap.add_argument("--raw")
    o = ap.parse_args()
    if o.raw:
        print_speech_spans(samples_of(o.draft, o.raw))
        return
    draft, _ = load(o.draft)
    idx = index(draft)
    audio = sorted(segments(draft, "audio"), key=start)
    of_type = {
        kind: [s for s in audio if idx[s["material_id"]].material.get("type") == kind] for kind in ("record", "music")
    }
    recorded = [s for s in of_type["record"] if o.first <= start(s) / S < o.last]
    if not recorded:
        sys.exit("no recorded VO in that range")
    lines = [measure(o.draft, idx, s) for s in recorded]
    print_lines(lines)
    print_music(idx, [s for s in of_type["music"] if start(s) / S < o.last and end(s) / S > o.first])
    if o.wav:
        render(lines, o.wav, min(o.last, end(recorded[-1]) / S) + 0.5)


if __name__ == "__main__":
    main()
