---
name: jolt-check
description: Find camera jolts (sudden shakes, swivels, the camera dropping away) at the start and end of clips in a CapCut draft, and show each one as a strip of frames to confirm. Use when the creator says "check for shakiness", "find the jolts", "this clip is shaky at the end", "swivel", "anything else jumpy?", right after assembling clips for a new long video or short (before voiceover), and again before export. The check never writes to the draft; fixes are a separate step.
---

# /jolt-check - find shaky clip starts and ends

Built Dec 2026 after the creator spotted three shaky stretches by eye in the Korea road trip. Most jolts come from pressing
record or stop: the last 0.1-0.3 s of a clip swings away. Reads drafts through [[capcut-edit]] (`tools/draftlib.py`).

## When to run it
**First pass: right after the clips are assembled**, before labels, script or voiceover (the creator, Dec 24 2026: "apply the
jolt check earlier in the video making process"). Same for new shorts. At that point just trim the jolt off.
Second pass before export, to catch new cuts; by then keep each clip's slot (step 4).

## 1. Scan
```bash
python3 tools/jolt_scan.py "<draft>"            # scan + frame strips (safe while CapCut is open)
python3 tools/jolt_scan.py "<draft>" --reuse    # redraw from the last scan; add --min 60 for only the strong ones
```
About 2.5 min for 700 clips, 1.2 min for 330 (M-series Mac, local footage). No AI cost until the strips are read.
It prints timeline times and writes `~/.cache/jolt-check/<draft>/jolts-N.jpg`, ten clips per image, five frames each.

**What it measures:** how far the whole picture shifts, in px at 1920 wide, per 0.1 s, in the first and last 0.7 s of
each clip as used. Steady clips: 0-12. Real jolts so far: 40-240. An edge counts only if it is also well above the
clip's own middle, so steady pans and walking shots are skipped.
**What it can't see:** a jolt in the middle of a clip, or gentle drift under 40 px. Clips of 0.2-0.8 s (sizzle cuts) are judged
whole since Dec 30 2026; before that they were skipped.

## 2. Look at every strip before calling it a jolt
The number alone is wrong about a third of the time. Not a jolt:
- a car, pole or person crossing the frame (the background stays put);
- an arm, spoon or page moving through a still shot;
- a view out of a car window, or a deliberate pan.

A jolt: the plate, table and background all slide or blur together, usually in the last frame or two.

## 2b. Blur check, same two moments, long videos too (Dec 30 2026)
`python3 ~/.claude/skills/capcut-edit/tools/blur_check.py "<draft>"`. It now also measures at full size: "SMEARED at full size"
means the clip looks fine as a thumbnail but is soft full screen, in the original file (not a CapCut effect). Two such clips
reached a sizzle because the old check ran shrunk-down and only on shorts. Always check the sizzle rows. The flag is a
prompt to look at a full-size frame, not proof: smooth food and dim rooms score low too.

## 3. Report
Send the strips to the creator (images, not paths) with a short table: time, what's on screen, strong or mild, and which
hits were false alarms. Let the creator pick unless they already asked for the fixes.

## 4. Fix (only when asked)
CapCut quit, timestamped snapshot or a copy of the draft first, clips found live by file name.
1. Trim the clip to its steady part. Find it with `tools/bin/shake <file> <from> <to>` (time, x shift, y shift per
   frame); cut about 0.1 s before the motion starts.
2. Keep the same slot on the timeline so voice, music and labels don't move: use spare steady footage at the other end
   first, then slow the clip, no lower than 0.5x.
3. If there isn't enough steady footage, say so instead of dropping the clip.
4. Rescan, and check the fixed clips are gone from the list.
