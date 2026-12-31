---
name: lfv-to-sfv
description: Turn a stop from the creator's recorded long-form vlog (LFV) into a vertical short (SFV) — reuse his recorded LFV voiceover lines for that stop, pick the vertical clips shot there, build a new CapCut draft with the house SFV pass (trim to VO, mute, grade, title stack, labels, rating), then 2-word subtitles once he runs auto-captions. Also covers copying LFV VO into SFV drafts that already exist. Use when the creator asks to "make an SFV from the LFV", "adapt the voiceovers to the shorts", "make a short for <place> using the vlog voiceover", or "what places are missing an SFV".
---

# LFV → SFV

Built from the Seoul vlog (`1024`) → 11 shorts (Dec 2026): `1018 (1)…(9)` by copying VO into existing drafts,
and Ugly Bakery `1214` + up.side coffee `1214 (1)` as brand-new drafts. Tools live in the
[[capcut-edit]] skill (`~/.claude/skills/capcut-edit/tools/`). Every rule there applies: CapCut quit
(`pgrep -x CapCut`) before every write, otherwise queue with `capcut_queue.py`; backups before edits;
The creator checks in CapCut before backups get trashed.

## 0. Which stops are missing a short?
List the LFV's stop title cards (text with `"\n\n\n\n"` = stop title, `Name / Area`) and compare with
existing SFV drafts' titles. For each candidate, measure its VO: words between its title card and the next
one, from the LFV's auto-caption track (`type == "subtitle"`, `words` with ms offsets). Rank:
- **≥ 20 s of VO about food** → strong short (Hyundai dessert, Ugly Bakery).
- **10–15 s** → short-short; fine for a café (up.side coffee, 13.8 s).
- **< 8 s or mostly logistics** ("the coffee is like Asian coffee") → skip or merge with a neighbour.
- Sights (festivals, LoL Park, libraries) → suggest a "things to do" short instead.
The LFV caption text is garbled for names (the cafe "up.side" came out as "Sarah") — read the signs in
the footage and ask the creator when unsure.

## 1. Find the VO window
From the LFV subtitle words, pick the first word of the stop's lines and the last word before the next
topic. Exclude lines that belong to the previous stop or to transit ("…and it's on to a few more stores").
Several pieces are fine (`[[88.5, 99.6], [99.8, 102.6]]`); gaps close up. The VO is already 1.2× and at
volume 3.16 in the LFV — reuse it as-is.

## 2. Find the vertical clips
LFV clips for that stop tell you the capture times (`DJI_YYYYMMDDHHMMSS_NNNN`). List **vertical** clips
from the same folder within ~±15 min (use `tools/mp4info.py` for orientation), grab mid-frames
(`tools/bin/grab`), tile one contact sheet, and choose 8–12 clips. **Grab by full file name** — file numbers
repeat across days.

Order them to the VO, not just capture order: storefront/line → menu/case → the dish when it's named →
bites at the end. Labels go on the clip where the dish first appears, timed to when the VO names it.

## 3. Build
Write a job and dry-run, then apply:
```bash
python3 tools/lfv_to_sfv.py job.json            # prints VO length vs sum(durs)
python3 tools/lfv_to_sfv.py job.json --apply    # duplicates donor, clips + VO, sfv_pass, copies VO .aac files
```
Job format is in the script header. `durs` must sum to the VO length (±0.4 s); ~1.3–2.9 s per clip.
New draft names: today's date `MMDD`, then `MMDD (1)`… — **check the name is free** (`1018 (10)` already
existed as one of the creator's own drafts).

Title stack follows the SFV rules (header above = cuisine/what you ate, title = place broken onto short
lines, under = `<area> <city>`). Rating only when the creator gives one.

After building, run [[jolt-check]] on the new short and trim any jolts before the creator records or adds captions.

## 4. VO files — the "media not found" trap
Recorded VO paths are **draft-relative** (`##_draftpath_placeholder_…##/audio_record/x.aac`). Any time VO
segments are cloned into another draft, the `.aac` files must be copied into that draft's `audio_record/`
too. `lfv_to_sfv.py` does it; for other copies run `tools/fix_vo_files.py "<draft>" --apply`
(matches by file name + duration, renames on clashes).

## 5. Existing SFV drafts instead of new ones
When the shorts already exist (`1018 (n)`), copy VO by title-card windows:
each stop's window is `[its title card − 3 s, next title/Day card − 3 s)`, minus the LFV's closing line.
Read card positions live from the LFV (the creator moves cards). Pattern: `queue/plans/seoul_vo_to_sfv2.py`.
Then trim the short so the video covers the VO (Kkanbu/Daeheung/Poem ended short of their VO).
The same idea moved SFV VO into a long video (fine dining `1210`): `queue/plans/finedining_vo.py`.

## 6. After the creator generates captions
`python3 tools/alt_subs.py "<draft>"` dry-run → read it for mishearings → add a `FIX` entry →
`--apply` (can't re-run afterwards). Korean words CapCut mishears: banchan→"punch on", Gangnam→"Kondom",
jjamppong→"champon", bossam→"possum", tteokbokki→"double key", gopchang→"gobchang", sikhye→"shikei",
Itaewon→"itawon", haebangchon→"Hey OK".

## Hand-off
Tell the creator: draft name, length, the VO lines used (first … last words), clip order, title/labels, and
anything guessed (names, which line belongs to which stop). Remind him to add captions in CapCut so the
2-word subtitles can follow.
