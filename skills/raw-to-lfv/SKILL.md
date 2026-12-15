---
name: raw-to-lfv
description: Build one of Jerry's long-form travel vlogs (LFV) from raw horizontal DJI footage — assemble the CapCut draft in capture order, read signs to get every stop/dish name, add LFV-style text (day cards, stop titles, dish labels), research and write the voiceover script in his voice into the Voiceover Scripts doc, then the post-recording passes (VO check, sizzle reel, route map, copyright audio audit). Use when Jerry asks to "pull the horizontal footage into the LFV", "add text/captions to the vlog", "write the script for the LFV", "add a sizzle reel", or starts a new trip vlog.
---

# Raw footage → LFV

Built from Seoul `1024` and the Korea road trip `1208` (Dec 2026). Uses [[video-sync]] for footage,
[[capcut-edit]] tools for the draft, [[jerry-voice]] for the script; the checklist in memory
(`lfv-trip-checklist`, `copyright-audio-check`) is the short version of this file. CapCut must be quit
before every write (else queue it); back up before edits; Jerry checks in CapCut before backups are trashed.

## 1. Footage
- Sync the camera first ([[video-sync]]: `ingest.py` dry-run → check `df -h` → `--apply` → `scan.py`).
  Ingest net-new only.
- Footage must stay **local until the video is posted** (unmounted SSD = offline media).
- Assemble horizontal clips at full length, in capture order:
  ```bash
  python3 tools/lfv_append.py "<draft>" --from DJI_…_0547_D.MP4 --to DJI_…_0958_D.MP4            # dry-run
  python3 tools/lfv_append.py "<new>" --new --donor 1208 --from … --to … --apply                 # new draft
  ```
  Vertical clips are skipped (they're for SFVs). Find the trip's start/end by tiling frames around date
  gaps; stop at the obvious boundary (landing somewhere else, a different trip). Jerry may delete clips
  in CapCut, so **refer to clips by file name, never by index** in later plans.

## 2. Names table (before any text or script)
Tile every clip (`tools/grab` + `sheet`, 50 per sheet, 10 columns) and read signs, menus and receipts.
Send Jerry one table: stop → name from the sign → area; dishes per stop; and what's uncertain. Past
corrections worth remembering: Skybay not "Skybar", Kikrus not "Kirkus", Sushi Mura in Pohang not Ulsan,
up.side coffee (its drink is "haebangchon coffee"). Ask once; don't guess silently.

## 3. On-screen text (LFV style, cloned from `1024`)
Plan rows `[clip file, kind, text, sub]` in footage order, then:
```bash
python3 tools/lfv_caps.py "<draft>" plan.json          # dry-run prints times
python3 tools/lfv_caps.py "<draft>" plan.json --apply  # appends; skips rows already there
```
Kinds: `D` day card ("Day 3" + "Gyeongju, Yeosu"), `T` stop title (name + area), `A` area-only card
("Sokcho" when arriving in a town), `L` dish label at the bottom. Rules from his Seoul edit:
- A **stop title** sits on the storefront/sign clip; sights get a title too (temples, bridges, markets).
- **Dish labels** go on the clip where the dish first appears, ~2.3 s, lower-case like his.
- **Day cards** at the first clip of each calendar day; update an earlier day's sub-line if the route grew.
- Not every clip needs text; drives and hotel rooms usually don't.

## 4. Script (research + voice)
Write into the Claude Doc "Voiceover Scripts — Seoul LFV + SFV backlog"
(your own scripts doc — set its link here),
one `###` section per beat headed `time · beat`. Follow [[jerry-voice]] exactly; the LFV specifics that
came out of comparing his recorded `1024` with my script:
- One **tight draft line per beat**. He wrote his own lines and ignored menus of options.
- **At most one fact per stop**, and only about what's on screen (Starfield's 50,000 books, Dabotap on the
  10-won coin, Chodang tofu made with seawater). History lessons get cut.
- Dish beat = how it's served → texture with cause → "I love how…" → one balance line for heavy dishes.
- Grounding line per scene (time, how they felt), a day-closing line, an opening promise and a close that
  calls back to it ("…a whole different side of Korea you can't see from Seoul").
- `[Jerry: …]` markers only for his reactions/favourites, not logistics.
- ~3.4–3.7 spoken words per timeline second overall; leave gaps for good live audio (ordering, reactions).
- Facts: verify or flag in a Sources section; names come from signs, not memory.
Pull live-audio facts from the LFV's auto-captions when he has generated them.

## 5. After Jerry records
1. **VO check**: every `record` segment at 1.2×, volume 3.16, no overlaps.
2. **Copyright audit** (before export): list music tracks per section and every clip with volume > 0.
   Mute market/shop/café/festival clips under VO. "Soul Instrumental Music"
   (music_id 7449267683298265097) got `1024` claimed twice — never use it; treat CapCut library tracks as
   unproven. Tell Jerry to upload private/unlisted first and wait for YouTube's copyright check.
3. **Sizzle reel**: 15 × 1 s best shots at the head (food close-ups alternating with sights), title cloned
   from `1024`'s opening (small line / big word / third line), everything else rippled later. Pattern:
   `queue/plans/roadtrip_sizzle.py` (picks by label text + clip offset; **preview the exact files** before
   applying — one pick landed on an info sign). Title text is Jerry's call ("Ultimate 5 Day / Roadtrip /
   Around Korea").
4. **Route map** for road trips: an animated HTML route map (not included in this repo) is the template (real
   Natural Earth coastline, camera zooms per day, photo card per stop from the footage, day chapter cards,
   MP4 export button). Swap `STOPS`, `LEGS` (drive minutes), and `PHOTOS`.
5. SFVs from this LFV → [[lfv-to-sfv]].

## Hand-off
Each pass: what changed (clip counts, minutes, text added), what's guessed, and what needs Jerry
(names, reactions, rating). Title/description for YouTube at the end: chapters from the stop cards.
