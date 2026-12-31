"""lfv_audit.py "<draft>" — read-only pre-export check of an LFV draft.
Video gaps / offline media / clip speeds, live audio, VO rule, music coverage + volume + banned track,
clicks vs song changes, LUT span, text list (for typos) + overlaps, things running past the end."""

from __future__ import annotations

import os
import sys

from draftlib import (
    BANNED_MUSIC, ROOT, S, Draft, Entry, Index, Segment, end, index, is_subtitle, load, near, refs_of, segments,
    start, text_of, tracks,
)  # fmt: skip

SLACK = 40_000  # about a frame
SONG_GAP = 1_000_000
CLICK_LEAD = 370_000  # a click sits this far before its song change
UNKNOWN: Entry = Entry("", {})  # pyright: ignore[reportArgumentType] - a segment whose material is gone


def clock(us: float) -> str:
    return f"{int(us // S // 60)}:{us / S % 60:04.1f}"


class Audit:
    def __init__(self, name: str) -> None:
        self.name = name
        self.draft: Draft = load(name)[0]
        self.idx: Index = index(self.draft)
        self.end = self.draft["duration"]
        self.issues = 0

    def bad(self, message: str) -> None:
        self.issues += 1
        print("  !!", message)

    def check_file(self, seg: Segment, what: str) -> None:
        path = self.idx.get(seg["material_id"], UNKNOWN).material.get("path", "")
        if "##_draftpath_placeholder" in path:  # CapCut writes the draft folder as a placeholder
            path = f"{ROOT}/{self.name}/" + path.split("##/", 1)[1]
        if path and not os.path.exists(path):
            self.bad(f"offline {what} at {clock(start(seg))}")

    def check_coverage(self, segs: list[Segment], slack: int, missing: str) -> None:
        """Report every stretch longer than slack that segs leave empty."""
        reached = 0
        for s in sorted(segs, key=start):
            if start(s) - reached > slack:
                self.bad(f"{missing} {clock(reached)}–{clock(start(s))}")
            reached = max(reached, end(s))
        if self.end - reached > slack:
            self.bad(f"{missing} {clock(reached)}–{clock(self.end)}")

    def video(self) -> None:
        print("VIDEO")
        for i, track in enumerate(tracks(self.draft, "video")):
            segs = sorted(track["segments"], key=start)
            if i == 0:
                self.check_coverage(segs, SLACK, "gap in main video")
            for s in segs:
                name = os.path.basename(self.idx.get(s["material_id"], UNKNOWN).material.get("path", ""))
                self.check_file(s, f"media {name}")
                if not near(s.get("speed", 1), 1):
                    print(f"  note: clip at {clock(start(s))} speed {s['speed']:.2f}")
            live = [s["volume"] for s in segs if s.get("volume", 0) > 0]
            volumes = f" (vol {sorted({round(v, 2) for v in live})})" if live else ""
            print(f"  track {i}: {len(segs)} clips, {len(live)} with live audio{volumes}")

    def audio(self) -> None:
        voice: list[Segment] = []
        music: list[Segment] = []
        clicks: list[int] = []
        for s in sorted(segments(self.draft, "audio"), key=start):
            material = self.idx.get(s["material_id"], UNKNOWN).material
            kind, name = material.get("type"), material.get("name", "")
            if kind == "record":
                voice.append(s)
            elif kind == "music":
                music.append(s)
            elif "click" in name.lower():
                clicks.append(start(s))
            self.check_file(s, f"audio {name}")
            if end(s) > self.end + SLACK:
                self.bad(f"{kind} {name} runs past end ({clock(end(s))})")
        self.voice(voice)
        self.music(music)
        self.clicks(clicks, sorted({start(s) for s in music if start(s) > S}))

    def voice(self, segs: list[Segment]) -> None:
        print(f"VO: {len(segs)} clips")
        reached = 0
        for s in segs:
            line = f"VO {self.idx[s['material_id']].material['name']} at {clock(start(s))}"
            if not near(s.get("speed", 1), 1.2):
                self.bad(f"{line} speed {s.get('speed', 1):.3f}")
            if not near(s.get("volume", 1), 3.1623, 0.02):
                self.bad(f"{line} volume {s.get('volume', 1):.2f}")
            if start(s) < reached - 1000:
                self.bad(f"VO overlap at {clock(start(s))} ({(reached - start(s)) / S:.2f}s)")
            reached = max(reached, end(s))

    def music(self, segs: list[Segment]) -> None:
        print(f"MUSIC: {len(segs)} segments")
        for s in segs:
            song, volume = self.idx[s["material_id"]].material, s.get("volume", 1)
            print(f"  {clock(start(s))}–{clock(end(s))}  {song['name']}  vol {volume:.3f}")
            if not near(volume, 0.3162):
                self.bad(f"music {song['name']} volume {volume:.3f} (not -10 dB)")
            if song.get("music_id") in BANNED_MUSIC:
                self.bad("banned (YouTube-claimed) track: " + song.get("name", ""))
        self.check_coverage(segs, SONG_GAP, "no music")

    def clicks(self, clicks: list[int], changes: list[int]) -> None:
        print(f"CLICKS: {len(clicks)} for {len(changes)} song changes")
        expected = [c - CLICK_LEAD for c in changes]
        for at in expected:
            if not any(near(x, at, 200_000) for x in clicks):
                self.bad(f"no click at song change {clock(at + CLICK_LEAD)}")
        for x in clicks:
            if not any(near(x, at, 200_000) for at in expected):
                self.bad(f"click at {clock(x)} not at a song change")

    def lut(self) -> None:
        used = [(s, self.idx.get(r, UNKNOWN).material) for s in segments(self.draft, "adjust") for r in refs_of(s)]
        luts = [(s, m) for s, m in used if m.get("type") == "lut"]
        if not luts:
            self.bad("no LUT")
        for s, m in luts:
            span = f"{clock(start(s))}–{clock(end(s))}"
            print(f"LUT {os.path.basename(m['path'].split(';')[0])} {m.get('value')} {span}")
            if start(s) > SLACK or self.end - end(s) > SLACK:
                self.bad(f"LUT covers {span}, not the whole video")
            if not near(m.get("value", 0), 0.5):
                self.bad(f"LUT strength {m.get('value')}")

    def text(self) -> None:
        print("TEXT")
        for track in tracks(self.draft, "text"):
            reached = 0
            for s in sorted(track["segments"], key=start):
                if is_subtitle(self.idx, s):
                    continue
                text, seconds = text_of(self.idx, s) or "?", (end(s) - start(s)) / S
                print(f"  {clock(start(s))} {seconds:4.1f}s  {text!r}")
                if start(s) < reached - 1000:
                    self.bad(f"text overlap on one track at {clock(start(s))}")
                if seconds < 0.5:
                    self.bad(f"text {text!r} only {seconds:.2f}s")
                if end(s) > self.end + SLACK:
                    self.bad(f"text {text!r} runs past end")
                if text != text.strip() or "  " in text.replace("\n", " "):
                    print(f"     note: extra spaces in {text!r}")
                reached = max(reached, end(s))


def main(name: str) -> None:
    audit = Audit(name)
    print(f"{name}: {clock(audit.end)}")
    audit.video()
    audit.audio()
    audit.lut()
    audit.text()
    print(f"\n{audit.issues} issue(s)")


if __name__ == "__main__":
    main(sys.argv[1])
