---
name: capcut-edit
description: Programmatically edit CapCut desktop drafts by modifying draft JSON — trim clip durations, mute video clips, apply the creator's standard LUT/color-grade adjust layer, add captions (title cards, food labels, star-rating slides) using his saved text presets, restack timelines, batch-edit segments without opening the editor. Standard opening pass on a fresh draft is trim → mute → grade. Use when the user wants to change clip durations, apply uniform trims, mute source audio, add the color grade/adjustment layer, label clips or dishes with captions, or make other timeline edits to a CapCut project/draft. Verified working on CapCut 9.0.0-beta2 (Mac).
user-invocable: true
allowed-tools:
  - Read
  - Bash
  - Edit
---

# /capcut-edit — programmatic CapCut draft edits

Edits CapCut desktop drafts by rewriting their timeline JSON directly. Verified
2026-08-02 on CapCut 9.0.0-beta2 (Mac), including on a draft with the
`Timelines/` multi-timeline structure (27-clip uniform trim).

## Tools (persistent — use these, don't rebuild them in a scratchpad)

All in `~/.claude/skills/capcut-edit/tools/` (set up 2026-11-03):

| tool | what it does |
|---|---|
| `draftlib.py` | `load(name)`, `save(name, D, duration)` (writes all 6 copies, refuses if CapCut is open, checks refs), `backup(name)`, `stack_y(title,size)`, `title_size(title)`, plus the typed draft shapes and the shared edits: `clone`, `place`, `add_segment`, `add_footage`, `set_text`, `replace_paths`. Check changes with `ruff check` and `pyright` (settings in the repo's `pyproject.toml`) |
| `sfv_pass.py jobs.json [--apply]` | full SFV pass — trim 1.5 s, mute, grade, title stack (spacing table), size-13 labels, rating. Job format in its docstring. Dry-run prints the label timings to check |
| `alt_subs.py "<draft>" [--apply]` | 2-word TikTok subtitles from his auto-captions; per-draft `FIX` (mishearings) and `LAYOUT` (size/y) dicts at the top |
| `sheet.sh "<draft>" [out.jpg] [cols] [--time] [--from S]` | contact sheet of every clip (label = clip index, or timeline second with `--time`); builds `bin/sheet` from `sheet.swift` on first use |
| `grab.swift` (`swiftc -O grab.swift -o bin/grab`) | full-resolution (1080×1920) still from a clip — use for reading menus; `qlmanage -s 1920` only gives 540×960 |
| `slow_check.py`, `blur_check.py` | flag clips slowed under 0.8x / out-of-focus clips; run on every short |
| `swap_clips.py plan.json [--apply]` | replace the clips in a time window, keep voice/captions/title (plan format in its docstring) |
| `music_level.py "<draft>" [--set 15 [--apply]]` | how far each song sits under the voiceover; `--set 15` puts every song 15 dB under it |
| `relink.py "<draft>" --from P --to P [--apply]` | rewrite media path prefixes (local ↔ SSD) in every draft file |
| `grade.py "<draft>" [--apply]` | house LUT on footage only, skipping rendered maps and cards |
| `sfv_refit.py spec.json [--apply]`, `sfv_add.py spec.json [--apply]` | fit a short's clips and labels to its recorded voice / add unused clips before the voice is cut |
| `media_library.py "<draft>" --from A --to B [--apply]` | put every clip in a file-name range into the draft's media panel |
| `lfv_script.py "<draft>" "<title>" out.md` | save a long video's recorded voiceover as a readable script |
| `drop_maps.py "<draft>" stop2 stop5 … [--apply]` | remove route-map clips between stops in the same neighborhood and close the gap on every track |
| `render_html.py file.html "<query>" <sec> out.mp4 [--size 1080,1920]` | render an HTML animation to MP4; `--size 1080,1920` for shorts (ladders, cards) |
| `capcut_queue.py add/list/run/watch` | **edit queue** — see below |

### Edit queue — one "close CapCut" per batch (the creator's request, 2026-11-03)

Never make the creator close CapCut once per edit. While he has CapCut open, queue
every write as a job, then start the watcher in the background:

```
python3 tools/capcut_queue.py add --drafts "1102" --desc "subs for Peek In" -- python3 alt_subs.py "1102" --apply
python3 tools/capcut_queue.py watch      # run with run_in_background; returns when the batch is applied
```

The watcher waits until CapCut has quit (+3 s for its final save), backs up each
job's drafts once, re-checks CapCut before every job, runs them in order, and
moves each to `queue/done/` with its output. Commands run from `tools/`. Tell
the creator "close CapCut whenever you're ready — the queued edits apply
automatically", and report results when the watcher finishes. Jobs left
pending (CapCut reopened) stay in `queue/pending/`.

## Where things live

- Drafts root: `~/Movies/CapCut/User Data/Projects/com.lveditor.draft/<name>/`
- Timeline file: `draft_info.json` (this CapCut version — NOT the
  `draft_content.json` older docs mention)
- **`Timelines/` structure (CRITICAL):** newer drafts have a
  `Timelines/<uuid>/` subfolder holding its own `draft_info.json`,
  `draft_info.json.bak`, and `template-2.tmp`. When present, THAT copy is
  authoritative — the top-level `draft_info.json` is a mirror CapCut
  regenerates on open. Editing only the top-level file gets silently reverted
  (CapCut restores from its own copies). Find the main timeline's uuid in
  `Timelines/project.json` → `main_timeline_id`.
- **Write the edited JSON to ALL copies** so no stale version survives for
  CapCut to restore from: `Timelines/<uuid>/{draft_info.json,
  draft_info.json.bak, template-2.tmp}` AND the top-level
  `{draft_info.json, draft_info.json.bak, template-2.tmp}`. (If no
  `Timelines/` folder exists, just the top-level three.)
- Project metadata: `draft_meta_info.json` (holds `tm_duration`; also set
  `tm_draft_modified` to current epoch **microseconds** to keep metadata
  consistent).
- Exported videos are separate — `~/Movies/CapCut/<project>/` — and are handled
  by the [[video-sync]] skill, not this one.

## Golden rules

1. **CapCut must be fully quit before editing.** It rewrites draft files from
   memory on save/quit and will clobber your edits. Check with
   `pgrep -x CapCut` — if running, ask the user to close it (or get consent to
   quit it; CapCut autosaves) and poll until it's gone.
2. **Back up the draft folder first**, always:
   `draftlib.backup(name)` or `draftlib.snapshot(name)`, saved in `~/Movies/CapCut Backups/`. Never put copies in the
   drafts folder: CapCut lists every folder there, hidden ones too, as a draft (`tools/tidy_backups.py` moves strays out).
3. **User verifies in CapCut before cleanup.** Have them open the draft and
   scrub it. Only then `trash` the backup (never `rm`). If broken, restore by
   replacing the draft folder with the backup.
4. **Times are microseconds.** 1s = 1_000_000.
5. Font lives in THREE places on a text material: `font_path` + `font_resource_id`
   (+ other `font_*`), the `fonts` list (CapCut preset fonts are named here, e.g.
   `"title": "Anton"`), and every `content.styles[].font`. Changing a font means
   replacing all three, or CapCut keeps rendering the old one.
6. **Re-check `pgrep -x CapCut` immediately before EVERY write**, not just at the
   start of a task. On 2026-10-25 a font change was silently lost because CapCut
   had been reopened since the last check and overwrote the draft on save.

## Timeline model

`draft_info.json` → `tracks[]` (filter `type == "video"`) → `segments[]`.
Each segment has:

- `source_timerange: {start, duration}` — which slice of the source file plays
- `target_timerange: {start, duration}` — where it sits on the timeline
- `speed` — at 1.0, source and target durations are equal; at other speeds
  `target = source / speed`

Top-level `duration` is the whole timeline length and must be kept consistent,
as must `tm_duration` in `draft_meta_info.json`.

## Recipe: set every clip to its first N seconds

```python
import json, os, glob, time
R = os.path.expanduser('~/Movies/CapCut/User Data/Projects/com.lveditor.draft/NAME')

# Authoritative file: Timelines/<main_timeline_id>/draft_info.json if it exists
src = f'{R}/draft_info.json'
tl_dirs = []
if os.path.exists(f'{R}/Timelines/project.json'):
    tid = json.load(open(f'{R}/Timelines/project.json'))['main_timeline_id']
    tl_dirs = [f'{R}/Timelines/{tid}']
    src = f'{tl_dirs[0]}/draft_info.json'

info = json.load(open(src))
CLIP = 1_500_000  # N seconds in microseconds
t = 0
for track in info['tracks']:
    if track.get('type') != 'video':
        continue
    for seg in track['segments']:
        seg['source_timerange'] = {'start': 0, 'duration': CLIP}
        seg['target_timerange'] = {'start': t, 'duration': CLIP}
        t += CLIP
info['duration'] = t
payload = json.dumps(info, ensure_ascii=False, separators=(',',':'))

# Write to every copy so CapCut can't restore a stale version
for d in [R] + tl_dirs:
    for name in ('draft_info.json', 'draft_info.json.bak', 'template-2.tmp'):
        p = f'{d}/{name}'
        if os.path.exists(p):
            open(p, 'w').write(payload)

meta = json.load(open(f'{R}/draft_meta_info.json'))
meta['tm_duration'] = t
meta['tm_draft_modified'] = int(time.time() * 1_000_000)
json.dump(meta, open(f'{R}/draft_meta_info.json','w'), ensure_ascii=False, separators=(',',':'))
```

Adaptations: to keep a clip's original in-point, leave `source_timerange.start`
alone and only shrink `duration`; clamp `CLIP` to the material's real length if
a source clip is shorter than the target duration; always restack
`target_timerange.start` values so there are no gaps or overlaps.

## Recipe: apply the creator's standard color grade (adjust layer) — verified 2026-08-06

The creator's house grade is an `adjust` track spanning the whole timeline with the
**Bennetts800_Daylight LUT at 0.5 intensity** (used in 40+ drafts; `.cube` at
`~/Library/Containers/com.lemon.lvoverseas/Data/Movies/CapCut/User Data/
Resources/Lut/Bennetts800_Daylight/`). To add it to a draft that lacks one,
clone from any graded donor draft (e.g. `0730`).

**Never grade animations we rendered** (route maps, day cards, rating cards, closings) — the creator, 2026-12-24. For any draft
that has them, run `python3 tools/grade.py "<draft>" [--apply]`: it grades the footage only, one adjust segment per
stretch, and skips everything in the draft's `assets/`. If maps/cards are added after grading, split the grade around them.

By hand, for a draft with no animations:

1. In the donor, take the track with `type == 'adjust'` (deep copy). Its one
   segment references three materials by id: `material_id` → a
   `materials.placeholders` entry (type `adjust`), and `extra_material_refs` →
   a `materials.effects` entry (type `lut`) + a `materials.hsl` entry.
2. Copy the track AND those three material objects into the target draft
   (append to `tracks` and the matching `materials.<category>` lists). Keeping
   the donor's UUIDs is fine — drafts are independent namespaces and keeping
   them preserves the cross-references.
3. Set the segment's `target_timerange` to `{start: 0, duration:
   <target draft's total duration>}`.
4. Skip drafts that already have an adjust track. Write all file copies as
   usual; verify refs resolve after re-parse.

The same clone-the-donor pattern is the way into other features: texts (clone
a caption material + text-track segment, swap the `content` string and its
style `range`), transitions, audio fades. Text materials are JSON-inside-JSON
in `content` — always clone an existing one, never build from scratch.

## Recipe: mute the main video clips — the creator's standard

The creator mutes source audio on the main video track (voiceover carries the edit).
Confirmed 2026-08-15: 70 of 92 drafts have every video clip at `volume: 0.0`.

```python
for track in d['tracks']:
    if track.get('type') != 'video':
        continue
    for seg in track['segments']:
        seg['volume'] = 0.0
        # leave last_nonzero_volume alone — it stays 1.0 so CapCut can unmute
```

Do NOT touch `audio`-track segments — those are the voiceover and must stay
audible. Together with the trim and the grade, this is the standard opening
pass on a fresh draft: **trim → mute → grade**.

## Current SFV small-text default — updated 2026-11-01

The creator explicitly requested **font size 13 instead of 15 for all smaller text in future short-form videos**. Use 13 for location and descriptor lines, food labels, and rating text. This overrides the older size-15 defaults below, including standard-style recipes; big restaurant titles keep their existing 35/45 sizing rule. Set both material.font_size and content.styles[].size to 13. This is a future-edit default; do not change already-approved drafts unless requested. Long-form title typography and voiceover subtitle sizing remain governed by their own styles.

### Shorts: more clips, not slow motion (the creator, 2026-12-29)

When the voice runs longer than the picture:

1. Add the place's unused vertical clips first (list the media panel against the timeline). Put each one under the words it matches.
2. Use more of each clip's own footage, or split a long clip into two parts around another shot.
3. Only then slow, and gently: 0.8x at the lowest, on one or two clips. Never half speed.
4. Still short? Ask before cropping horizontal clips or cutting a voice line.

Keep the voice, captions and title where they are and swap only the picture. Example: one short went from 12 slowed clips (0.51x) to
4 (0.82x+) by adding six unused clips. Drop out-of-focus clips when a sharp one of the same dish exists.

**Run both checks on every short before handing it over, and again before export** (no AI, safe while CapCut is open):

- `python3 slow_check.py "<draft>" [--floor 0.8]` lists clips slower than the floor.
- `python3 blur_check.py "<draft>" [--under 70] [--all]` scores sharpness. A flag means "look at the frame": most are close-ups with a
  blurred background. A real one is soft all the way through. Check several moments of the clip before cutting it.

To fix either: `python3 swap_clips.py plan.json [--apply]` replaces the clips in a time window and leaves voice, captions and title alone.
Then rerun both checks, since a swapped-in clip can be soft too.

## The creator's house style (surveyed across 92 drafts, 2026-08-15)

Reference for future automation — verified frequencies, not guesses:

- **Format:** 1080×1920 vertical, 30 fps (84/92 drafts).
- **Video clips:** muted (see above); essentially never speed-ramped.
- **Voiceover:** `record`-type audio from CapCut's `audio_record` folder, sped
  to **1.2×** (221 segments / 35 drafts). Exact relation:
  `target_duration = source_duration / 1.2`. Some segments also get
  `volume: 3.16` (≈ +10 dB).
- **Captions:** see the dedicated recipe below.
- **Transitions:** "Film Change" is the only one used (25 uses / 5 drafts).
- **Not a pattern:** `material_animations` exist in 92% of drafts but are
  empty placeholders (2955 empty vs 7 real). Ignore them.

## Recipe: captions — verified 2026-08-15 on draft `0815`

### The creator's two saved text presets (the source of truth for styling)

`~/Library/Containers/com.lemon.lvoverseas/Data/Movies/CapCut/User Data/Cache/onlineMaterial/*.textpreset`
— plain JSON, `style` block holds everything. Read them at runtime rather than
hardcoding; he may re-save them.

| preset file | role | content | font_size | transform_y |
|---|---|---|---|---|
| `…Text presets3.textpreset` | **bigtext** (title) | `"Tire shop\nTaqueria"` | 35 | 0.0 |
| `…Text presets2.textpreset` | **subtext** (everything else) | `"South Los Angeles"` | 15 (preset; **use 13**) | −0.2818 |

Identify them by content: the bigtext one is multi-line. Both share: font
RailroadGCC (`font.ttf`, resource id `7548828893893971201`), `color #ffffff`,
`alignment 1`, `letter_spacing 0`, `line_spacing -0.13`, and a drop shadow
(black, angle −45, distance 8, alpha 0.65).

### Line spacing: UI value ↔ stored value

`stored = 0.02 + UI × 0.05`. The creator asks for spacing in UI numbers — **"line −3"
means `line_spacing: -0.13`** (which is what both presets use). Check: UI −2 →
−0.08, −4 → −0.18, −5 → −0.23, −6 → −0.28 — all observed in his drafts.

### Sizing and placement (medians over the 46 `font.ttf` drafts)

| role | size | `clip.transform.y` | duration |
|---|---|---|---|
| title centre (bigtext) | **35 or 45** — see rule below | 0.0 | ~1.5 s, one clip — does **not** span (coverage 0.27) |
| title above (subtext) | **13** (was 15 before 2026-11) | ≈ +0.25 (median; range +0.15…+0.40) | same as title — **omit entirely** when he gives no cuisine/descriptor line, leaving a 2-part title |
| title under (subtext) | **13** (was 15) | −0.2818 (preset value = median) | same as title |
| body/food label | **13** (was 15) | −0.697 | **spans to the next caption** (see below) |
| rating | **13** (was 15) | ≈ +0.169 | last clip, ~1.5–2 s |

#### Title-stack spacing scales with the title's height — CHECK EVERY TIME (2026-11-03)

The creator flagged that the title and its above/under lines sat **too close
together** on 2-line titles built with the old 1-line defaults (+0.252/−0.282; table updated 2026-12-24 from one-line stacks pulled in by hand).
His own manual fixes across ~40 drafts show the gap must grow with the number
of title lines and the title size. Use this table (title y = 0, line spacing
−0.13), never the 1-line values for a multi-line title:

| title | above y | under y |
|---|---|---|
| 1 line, 35 | +0.209 | −0.218 |
| 1 line, 45 | +0.226 | −0.235 |
| 2 lines, 35 | +0.29 | −0.32 |
| 2 lines, 45 | +0.30 | −0.34 |
| 3 lines, 35 | +0.37 | −0.37 |

Evidence: 2-line 45 titles he moved the under line to −0.307…−0.36 (median
≈ −0.32/−0.34) and above to +0.29/+0.30; 3-line 35 to ±0.37. Before handing
off any caption pass, list each draft's title line count and confirm the
stack used this table. With the TikTok subtitle layer at −0.4167, the −0.34
under line still clears it.

#### Title line-breaking and size go together (learned 2026-08-15 from his edits)

The creator breaks titles onto **short lines** and then sizes the type to fill the
width. ~65% of titles are multi-line (18 two-line, 13 three-plus, 17 one-line).
The size follows the **longest line**, not the total length:

| longest line | size |
|---|---|
| ≤ 6 chars | **45** (occasionally 50) |
| 7+ chars | **35** |

Verified: `'Myka'`→45 · `'Mitr\nThai'`→45 · `'Kei'`→45 · `'Holbox'`→45 ·
`'Hatoya'`→50 · `'Hana\nGelateria'`→35 (longest line "Gelateria" = 9).

So **break a two-word restaurant name onto two lines** — he corrected
`'Mitr Thai'`→`'Mitr\nThai'` and bumped 35→45, and `'Myka'` 35→45. Default to
breaking at the word boundary and picking the size from the table. Note the
bigtext preset stores `font_size: 35`, but that's just its last-saved state —
**use the rule, not the preset's size.** Everything else in the preset
(spacing, colour, shadow, font) still applies.

Don't over-fit his per-draft nudges of the above/under `y` (he moved them a few
hundredths in some drafts and not others) — use the medians above as defaults.

**Long dish names:** break onto two lines past ~20 chars so the type doesn't
render tiny — e.g. `'Creamy Mentai\nBacon Pasta'`,
`'khao pad nam prik\nkak moo'`. He flags this himself when he expects it.

Older drafts (`ZY Fervent.ttf`, `Anton-Regular.ttf`) use sizes 10/14 — do NOT
clone styling from those; they'll look wrong. Prefer the presets, or a recent
`font.ttf` draft (`0730`, `0728`, `0725`, `0802 (2)`).

### Duration rule — a caption covers its whole subject

Body labels run from their start until the **next caption starts** (or end of
video): median ratio 1.00, 239/287 at ≥0.9. **One dish spans multiple clips** —
never give a food label a single-clip duration. Titles are the exception (short,
one clip).

**Exception — non-food footage at the end.** If the video ends with a long run
of clips that aren't food (a concert set, scenery), stop the last food label
where that run begins instead of carrying it to the end. Confirmed on `0816`
(Zedd in the Park): labels stopped at clip 13 and the 11 performance clips play
uncaptioned. Not every draft is a restaurant — events get a title, food labels
over the food section only, and the rating only if he gives one.

**Multi-vendor crawls** (food-truck plazas, food courts, festivals): he names
both the **vendors** and the **dishes**, and they interleave. A vendor label
usually sits on the single clip panning past that truck/stall sign, while the
dish it sold gets a longer span later. Read the signs in the frames to place
vendor labels — they're almost always legible (`0904`: Rollin Bagels, Deploy
Coffee, Corgi Jianbing). The list he gives may not be in footage order; follow
the footage and flag it.

### Text swap mechanics

- Set `content.text`, and every `content.styles[].range` to `[0, N]` where
  **N is the UTF-16 length**, not `len()`: `len(s.encode('utf-16-le'))//2`.
  (`'🌟\nRecommend'` is 11 chars but range `[0,12]`.) Safest with emoji: clone a
  caption that already has the exact string and don't retype it.
- Font size lives in **two** places — `material.font_size` AND every
  `content.styles[].size`. Set both or CapCut renders the old size.
- Each cloned caption needs a **fresh UUID** for the segment `id`, the text
  material `id`, and each `extra_material_refs` entry (they point at
  `material_animations` placeholders). Unlike the single adjust layer, reusing
  donor UUIDs here collides.

### Track layout

Segments on one text track may not overlap in time. **Simultaneous captions
(a stacked title) need one text track each.** Give each track a distinct
`track_render_index` and set the same value on its segments. Non-overlapping
captions can share a track — e.g. title on track 1, then the food label later on
track 1, with the rating on track 2 if it overlaps the food label.

### Rating slide (last clip)

Scale, always emoji-line then phrase: `🌟\nRecommend` (27 uses) ·
`🌟🌟\nHighly Recommend` (22) · `🌟🌟🌟\nStrongly Recommend` (several) ·
`🌟🌟🌟🌟\nStrongly Recommend`. "1 star recommend" → `'🌟\nRecommend'`.

### Deciding WHICH clips get which label

The creator supplies the food names; the job is mapping them to clip groups.

1. **Look at the footage.** `qlmanage -t -s 300 -o <dir> <file.mp4>` writes a
   PNG per clip (no ffmpeg needed, and ffmpeg is not installed). Name them
   `00.png, 01.png…` in timeline order, then tile them into ONE numbered
   contact sheet per draft and read that instead of individual frames:
   `swiftc -O tools/sheet.swift -o <scratch>/sheet && <scratch>/sheet <frames_dir> <out.jpg> 6`
   (source in this skill's `tools/sheet.swift`; no PIL available). One image
   read per draft instead of one per clip — a 12-draft / 230-clip batch took
   12 reads. Zoom into single frames only when a boundary is ambiguous.
   (Watch the loop bounds — a paths file written with `'\n'.join()` has no
   trailing newline, so a naive `while read` skips the last clip.)
1b. **Start the label at the dish's FIRST appearance, not its cleanest shot.**
   A label starts as soon as the finished dish is on screen — including being
   handed over at a counter, or presented tableside as a raw ingredient / clay
   pot before serving. He moved `'myka special'` back one clip (9.0→7.5 s) for
   exactly this. Prep shots that precede the dish's own group (a chef grilling
   for a course two dishes later) stay where they fall, inside the previous
   label's span.
1c. **Look for a menu photo among the clips** — he often shoots the printed
   menu. It names the dishes and their order verbatim, which turns guesswork
   into verification (`0815 (6)`'s clip 4 listed all ten kaiseki courses with
   descriptions; `0815 (2)`'s clip 32 confirmed the "strawberry fields" roll).
1d. **Caption order follows the FOOTAGE, not the menu.** On `0815 (6)` the
   menu lists Wagashi before Matcha but he edited matcha first; he confirmed
   captions should match what's on screen. Flag the conflict rather than
   silently reordering.
2. Capture-time gaps are a **weak hint only** — DJI filenames carry
   `YYYYMMDDHHMMSS`. Even knowing the number of dishes, "K largest gaps" matches
   his real placement only ~50% of the time (86% on tasting menus, 0% on travel
   footage). Never place labels on gaps alone. iPhone `IMG_*.MOV` files carry no
   timestamp in the name at all.
2b. **Exception — courses served one at a time.** When dishes look nearly
   identical (KazuNori hand rolls, `0828`) but arrive sequentially, clustering
   capture times beats looking. Group clips where the gap to the previous clip
   exceeds ~60 s; each cluster is one serving. Cluster *size* is informative
   too — a double-length cluster usually means two of that item were served
   together (his two crab rolls). Confirm the cluster→name mapping with him
   before writing, especially when cluster count ≠ dish count.
2c. **Use both methods together — neither alone is enough.** Dishes that arrive
   close together get merged by clustering: on `0828 (4)` (Soothr) the pork
   dumpling and miang kana were shot 29 s apart, inside one cluster, but are
   obviously different dishes on screen. Cluster to get candidate boundaries,
   then confirm each one visually and split where the frames disagree.
3. **Show a proposed clip→label table and get approval before writing.**

After any edit: re-parse the JSON (`json.load`) as a sanity check, print the
new segment table, and hand off to the user to verify in CapCut.

## Cautions

- **Trimming desyncs captions and voiceover.** The trim recipe restacks only
  the video track. On a draft that already has `text` or `audio` tracks, those
  keep their original timings and drift out of sync. Every draft trimmed so
  far has been video-only. Before trimming a draft with captions/audio, either
  shift those tracks by the same deltas or confirm with the user first.
- Untested beyond duration/trim/mute/grade edits: transitions, keyframes, and
  text edits may reference timings elsewhere (e.g. `keyframes`, `materials`).
  Inspect before editing those; keep edits minimal.
- The JSON format is undocumented and may change with CapCut updates — re-verify
  after app upgrades before trusting the recipe. The `Timelines/` structure can
  appear on an EXISTING draft after the user edits it in CapCut (observed
  2026-08-02: a draft edited fine at top level in the morning grew a
  `Timelines/` folder that afternoon) — always re-check for it, per draft, per
  session.
- CapCut drafts reference DJI source footage by absolute path — moving/deleting
  local source files breaks drafts (see [[video-sync]]).

## Recipe: TikTok-style 2-word subtitles (verified 2026-10-25 on `1001`)

Don't transcribe yourself — have the creator run CapCut's **auto captions** first.
They land as a text track whose materials have `type: "subtitle"` and a
`words` dict: parallel lists `text`, `start_time`, `end_time` in **ms relative
to the segment start**, already in timeline time (voiceover speed included);
space-only entries separate words. Rebuild that track:

1. Flatten all words to absolute timeline µs (`seg_start + ms*1000`).
2. Chunk into ≤2 **words** — count with `len(text.split())`, because CapCut
   sometimes stores a phrase as one token ("New York"). Don't pair across a
   pause >250 ms or across original segment boundaries.
3. Each chunk runs from its first word's start until the next chunk starts
   (hold ≤0.6 s after the last word, minimum 0.15 s).
4. Style: see ALT STYLE below (size 8, `y = -0.4167` = UI -800; clear of the
   title stack at 0/±0.28 and food labels at -0.697).
5. Replace the subtitle track in place (keep its `track_render_index`), drop
   its old materials. Fix known mishearings (he said "Mam" → heard "mom";
   "betel" → "beetle").

## ALT STYLE — "Voiceover / TikTok subtitles" (defined 2026-10-25 on `1001`)

Use when the creator asks for subtitles, TikTok captions, or "the alt style". The
standard style (above) is unchanged and stays the default. Values below are
his own tweaks in CapCut, read back from the draft — not my guesses.

**Prerequisite:** he runs CapCut auto-captions on the voiceover first; then
apply the 2-word chunking recipe above.

| layer | font | size | `clip.transform.y` | notes |
|---|---|---|---|---|
| subtitles (≤2 words) | CapCut built-in `en.ttf` (mixed case) | **8** | **-0.4167** (UI Y **-800**) | white, black outline, keep shadow; last caption ends exactly at the last video clip's end |
| title centre | RailroadGCC `font.ttf` | 35/45 rule | 0.0 | unchanged |
| title above / under | RailroadGCC | **13** | **+0.192 / -0.193** | tighter to the title than standard |
| dish labels | RailroadGCC | **13** | -0.697 | same as standard (13) |

- The **font split is the whole point**: subtitles are mixed-case sans with an
  outline ("speech"), everything else stays RailroadGCC caps ("graphics").
- Subtitle font fields: copy them from a CapCut auto-caption material
  (`font_path: "en.ttf"`, `fonts: []`, empty `font_resource_id`), so they
  replace every font field including the `fonts` list.
- Outline (verified rendering): material `border_color "#000000"`,
  `border_width 0.08`, `border_alpha 1.0`, plus in every content style
  `"strokes": [{"content":{"solid":{"alpha":1.0,"color":[0,0,0]}},"width":0.08}]`.
- Size lives in both `font_size` and `styles[].size`; set both.
- Position units: stored `transform.y` = CapCut UI Y px / 1920 (canvas height),
  so UI -800 → -0.4167. (Changed from -0.45 on 2026-10-25 by the creator.)
- Timing: **no subtitle in the first 0.2 s** — the first chunk starts at
  ≥200000 µs (clamp its start, keep its end). The **last** subtitle chunk runs to the end of the last video clip
  (not the voiceover/timeline end, not +0.6 s hold).
- `1001` (Mam) has no rating slide in this style.
- Reusable script: `tools/alt_subs.py` (dry run by default, `--apply` writes
  all 6 copies). Clones the finished subtitle look from `1001` as template;
  edit its FIX (mishearing fixes, multi-token, e.g. `('l','a c')`→LIC) and
  LAYOUT (title above/under → 13 at ±0.19, labels/rating → 13) dicts per draft.
  Applied 2026-10-25 to `1001 (8)`, `(12)`, `(4)`, `(3)`. Usage:
  `python3 tools/alt_subs.py "<draft>" [--apply]` (run from the drafts dir is not required).

## Offload rule — VOICEOVER FIRST (the creator, 2026-11-04)

Never move a draft's footage to the SSD until it has a recorded voiceover
(`record` audio). Edited-but-no-VO drafts (the scripts backlog) keep their clips
local — Anixi/DAMO/Butterfield were offloaded too early and had to be pulled
back. `tools/offload.py` refuses such drafts.

Also check the VO was **sped up to 1.2×** before offloading or calling a draft
done — Jajaja went out at 1.0× and its footage had to come back so the creator could
fix it. `tools/vo_check.py "<draft>"` flags any `record` clip still at ~1.0×
(1.1–1.3 are his deliberate nudges); `offload.py` runs it and refuses. Drafts
before ~July 2026 predate the 1.2× habit — don't flag those.

## Footage offloaded to SSD (2026-10-25)

**2026-11-03 batch:** finished SFVs with no same-visit landscape footage were
relinked to `/Volumes/Extreme SSD/video-archive/...` and their local clips
trashed (304 clips, 3.4 GB): 0904, 0904 (1), 0913, 0913 (1), 0913 (2),
0913 (5), 1001 (4), 1001 (8), 1001 (11), 1030, 1030 (1), 1030 (2), 1030 (4).
Kept local: Toraji 1001 (10) (in progress), Los Taco 1001 (12) (iPhone clips
in ~/Downloads, unarchived). 0702 (2) Jajaja was pulled BACK from the SSD to
~/Documents/DJI/2026-04 and relinked locally for VO work. A draft that "looks
broken" with all clips missing is usually SSD-linked with the SSD unplugged.

**CapCut is sandboxed** (app-sandbox + user-selected files + security-scoped
bookmarks). Rewriting a draft's paths to files in a folder CapCut has never
been granted (e.g. a freshly created ~/Documents/DJI/2026-04 after a pull-back)
leaves the draft showing "media missing" even though every path exists. JSON
edits can't grant access: the creator has to relink once in CapCut (click the
missing clip → Relink → pick the folder). Prefer restoring files into a folder
CapCut already uses, and warn him about the one-time relink. Also: opening a draft
while its media is missing makes CapCut zero each video material's
width/height/material_name/local_material_id and flip has_audio/is_copyright
(seen on 0702 (2), Nov 2026). If his in-app Relink then refuses, restore those
fields from an older backup of the draft (match material ids).
96 edited drafts were relinked to `/Volumes/Extreme SSD/video-archive/...` after their
local clips were trashed: Asia-trip verticals, Beijing (`0405`), Eva Air (`0520`),
2026 Chicago/US verticals, Aug-2026 NYC verticals. Their `materials.videos[].path`
point at the SSD — opening/re-exporting them needs the SSD mounted. Kept local:
horizontal YouTube footage (Tokyo `0308 (1)`, `0503`, `0614 (1)`, `0615`, `0625`),
Yamada `0815 (6)`, all Sep/Oct 2026 drafts, unedited drafts.

**Sandbox grants are per file (found 2026-12-15).** CapCut keeps one security-scoped
bookmark per media path in `~/Library/Containers/com.lemon.lvoverseas/Data/Library/Preferences/com.lemon.lvoverseas.plist`
(key = absolute path, value = bookmark bytes signed by the sandbox, so we can't write them). A file that
was trashed and then re-copied from the SSD keeps a stale bookmark that points at the old file, so it shows
as missing. A file CapCut never imported has no bookmark at all. Either way, the fix is in the app: open the
project → **Import** → open the folder → **Cmd+A** → Open, then reopen the project. Prefer Finder
"Put Back" over re-copying when restoring clips that a draft already used. Check coverage by comparing
the draft's `materials.videos[].path` against the plist keys.
