---
name: raw-to-lfv
description: Build one of the creator's long-form travel vlogs (LFV) from raw horizontal DJI footage — assemble the CapCut draft in capture order, read signs to get every stop/dish name, add LFV-style text (day cards, stop titles, dish labels), research and write the voiceover script in his voice into the Voiceover Scripts doc, then the post-recording passes (VO check, sizzle reel, route map, copyright audio audit). Use when the creator asks to "pull the horizontal footage into the LFV", "add text/captions to the vlog", "write the script for the LFV", "add a sizzle reel", or starts a new trip vlog.
---

# Raw footage → LFV

Built from Seoul `1024` and the Korea road trip `1208` (Dec 2026). Uses [[video-sync]] for footage,
[[capcut-edit]] tools for the draft, your voice guide (not included) for the script; the checklist in memory
(`lfv-trip-checklist`, `copyright-audio-check`) is the short version of this file. CapCut must be quit
before every write (else queue it); back up before edits; the creator checks in CapCut before backups are trashed.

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
  gaps; stop at the obvious boundary (landing somewhere else, a different trip). The creator may delete clips
  in CapCut, so **refer to clips by file name, never by index** in later plans.

## 1b. Jolt check (right after assembly, before text, script or voice)
Run [[jolt-check]] on the new draft as soon as the clips are in. The creator asked for it this early (Dec 24 2026).
Nothing is timed to the clips yet, so just trim the jolts off; no need to slow clips to hold their slot.
Confirm hits by eye, let the creator pick on a review page with looping clips, then run it again before export.

## 2. Names table (before any text or script)
Tile every clip (`tools/bin/grab` + `sheet`, 50 per sheet, 10 columns) and read signs, menus and receipts.
Send the creator one table: stop → name from the sign → area; dishes per stop; and what's uncertain. Past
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
  Find the days from DJI file timestamps with a **4am cutoff** (after-midnight clips belong to the night
  before; Vegas `0625` Bellagio-after-Absinthe was 00:xx). `D` works on any draft, including ones whose other
  text is in the shorts' style. Sub-line = areas ("Chinatown, The Strip"); last half-day = "Flying home".
  Flag when the day count contradicts the title ("3 days in Las Vegas" vs 4 calendar dates).
- Not every clip needs text; drives and hotel rooms usually don't.
- **Transition clicks = song changes only** (the creator, 2026-12-15: "too many click sounds — it should only be
  when we have transition in between songs"). "Mouse click 1" (0.77 s, vol 1.0) 0.37 s before each music
  segment that starts after 0:00 — verified on `1024`, `0405`, `0614 (1)`; NOT before every title.
  `queue/plans/lfv_clicks.py "<draft>"` removes all clicks and rebuilds them from the music track, so
  re-run it after any music change.

## 4. Script (research + voice)
Write into the Claude Doc "Voiceover Scripts — Seoul LFV + SFV backlog"
(your own scripts doc — set its link here),
one `###` section per beat headed `time · beat`. Follow your voice guide (not included) exactly; the LFV specifics that
came out of comparing his recorded `1024` with my script:
- One draft per beat, not menus of options (he ignored those) — but **err long, with extra descriptors**
  (the creator, 2026-12-15: "bias towards the script being too long or extra descriptors"). He trims; he can't
  add color he wasn't given. Size beats at ~3.5 w/s of the gap, then overshoot.
- **Describe what's on screen, per beat** — tile the gap clips first and write from the frames:
  - drinks/desserts: layers, texture, flavor ("sweet banana milk under earthy matcha, grassy finish");
  - hotel room like Park Hyatt / Cosmo: room type (ask), living area, bed, bathroom details, the view;
  - walks between stops: the landmarks passed in order (Paris, Caesars fountains, Sphere, Wynn waterfall);
  - shows/attractions: venue, setting, what happens, one fact (Absinthe's Spiegeltent, the Gazillionaire);
  - shops: the specific things on the shelves (produce plushies with faces, Miffy blind boxes).
  Footage can answer questions too: the conservatory's golden horses = Year of the Horse.
- **Places get descriptors like dishes do** (the creator, 2026-12-16 on LA): for every cafe, restaurant, market or
  sight, describe the space from the frames (colors, materials, signage, crowd, smell, what's on the
  shelves) plus one "why it's popular" fact, the same way a dish gets texture + flavor.
- **One unified script per LFV** (the creator: "just give me one unified script"): a single top-to-bottom section
  timed to the current cut, ▶ marking his recorded VO and a line for every gap. When the cut changes,
  replace the section; don't stack "context pass" / "gap fill" blocks.
- **Write the extended script by default** (2026-12-30). Sights, neighborhoods and landmarks get a 3-5 sentence story that starts from something on screen:
  what it is, what happened, why it matters, then back to the visit. Food stops keep to one fact.
- Dish beat = how it's served → texture with cause → "I love how…" → one balance line for heavy dishes.
- Grounding line per scene (time, how they felt), a day-closing line, an opening promise and a close that
  calls back to it ("…a whole different side of Korea you can't see from Seoul").
- `[the creator: …]` markers only for his reactions/favourites, not logistics.
- ~3.4–3.7 spoken words per timeline second overall; leave gaps for good live audio (ordering, reactions).
- Facts: verify or flag in a Sources section; names come from signs, not memory.
Pull live-audio facts from the LFV's auto-captions when he has generated them.

### LFVs built from posted shorts (Vegas `0625`, LA `1215`, fine dining `1210`)
- Copy each short's recorded VO in (`queue/plans/finedining_vo.py` / `la_vo.py`; overlapping clips go in
  lanes on extra audio tracks), then measure coverage: merge `record` intervals, list gaps > 4 s. Typical
  coverage is only 25–40%, so the "gap lines" section is most of the script.
- **Respace when the LFV section is longer than the short.** Copied VO keeps the short's internal timing,
  so a 1:54 short inside a 4:33 section (Joo Ok) bunches every line at the start, ahead of its dish. Anchor
  each clip to its dish label instead.
- A short with a script he wrote but never recorded (Oyatte `1209 (1)`): reuse his lines verbatim (typos
  fixed), mark them YOURS vs NEW, and add color around them.
- Compilations (fine dining): opening promise over the first map, a transition per map card, a close that
  compares all stops and asks his favorite.

### Frames for many clips
`qlmanage -o` needs an existing dir per call; run 6 in parallel with a Python ThreadPoolExecutor (one temp
dir per clip, then move the PNG). Don't use `sips --cropOffset` to slice a tall contact sheet (it crops from
the wrong origin); build one sheet per time range instead.

## 5. After the creator records
1. **VO check**: every `record` segment at 1.2×, volume 3.16, no overlaps.
   `queue/plans/vo_normalize.py "<draft>"` fixes all three. CapCut's 1.201–1.206 counts as 1.2.
   VO copied in from shorts carries over the shorts' misses, such as clips left at 1.0× or 1.1× and
   +13/+14 dB, so run it on every LFV built from shorts.
2. **Copyright audit** (before export): list music tracks per section and every clip with volume > 0.
   Mute market/shop/café/festival clips under VO. Banned (claimed): "Instrumental Inspirational Piano Background" (7378289089068271635, Joo Ok in 1210). "Soul Instrumental Music"
   (music_id 7449267683298265097) got `1024` claimed twice — never use it; treat CapCut library tracks as
   unproven. Tell the creator to upload private/unlisted first and wait for YouTube's copyright check.
   **Filling a music bed** (Vegas, Dec 2026; the creator chose this over YouTube Audio Library): reuse tracks
   from his posted vlogs (Saturday, Lazy Afternoon, Lazy River, Golden Hour, SUNNY DAY, Filtered Sunlight,
   MINI VLOG., Natural Emotions, Mahogany Moon, Horizon Glow, Chill Daily Groove), cloned from the donor
   segment with its fades, vol 0.316 to start (rebalance once voice is in), cut at a stop-title boundary (≥30 s per track, no 20-second tail
   track). **Live audio**: mute by section — keep only sit-down meals at 0.1; mute casinos, shows, shops,
   attractions, bars and loud-music restaurants (Best Friend). Pattern: `queue/plans/vegas_audio.py`.
   **Music tools** (generic, `queue/plans/`, dry-run unless `--apply`):
   - `music_fill.py "<draft>" "<track>" <donor> [--db -10]` fills every music gap over 5 s. Re-run the
     gap check after any swap or trim, because the creator's trims leave holes.
   - `music_volume.py "<draft>" [--db -10]` puts every music segment at one level. Use it only to reset levels; the final
     balance is 15 dB under the voice, song by song: `../capcut-edit/tools/music_level.py "<draft>" --set 15`,
     because songs differ in loudness. Run [[video-check]] at each stage.
   - Swapping songs between slots: `vegas_music_swap.py` is the pattern (swap materials, keep the slot
     lengths, fill the remainder from the pool). His pick for the intro: Golden Hour.
   - After any music change, re-run `lfv_clicks.py`.
3. **Sizzle reel**: 15 × 1 s best shots at the head (food close-ups alternating with sights), title cloned
   from `1024`'s opening (small line / big word / third line), everything else rippled later. Pattern:
   `queue/plans/roadtrip_sizzle.py` (picks by label text + clip offset; **preview the exact files** before
   applying — one pick landed on an info sign). Title text is the creator's call ("Ultimate 5 Day / Roadtrip /
   Around Korea").
4. **Route map** for road trips: an animated HTML route map (not included in this repo) is the template (real
   Natural Earth coastline, camera zooms per day, photo card per stop from the footage, day chapter cards,
   MP4 export button). Swap `STOPS`, `LEGS` (drive minutes), and `PHOTOS`.
5. SFVs from this LFV → [[lfv-to-sfv]].

## 6. Finish pass (before the creator exports)
Vegas `0625` (Dec 2026) was the fastest LFV so far. The order that worked:
1. Days and text → music bed and muting → clicks → script → the creator records → he trims.
2. **After his final trim, run `tools/lfv_audit.py "<draft>"`** (read-only, fine while CapCut is open),
   then list every clip with live audio by timeline time. KEEP ranges written in seconds drift after
   trims: on Vegas, Fremont Street and the airport lounge slid into "meal" ranges and stayed unmuted.
   Also read the text list for spelling (s'mores, za'atar, 85°C) and for capitals in lowercase labels.
   Then re-check everything against the new timeline:
   - music: no gaps, each song 15 dB under the voice (`music_level.py`);
   - clicks: rebuild them with `lfv_clicks.py`;
   - VO: run `vo_check.py`;
   - LUT: grade all footage at 0.5 but **not our rendered maps/cards** (`capcut-edit/tools/grade.py`) (Bennetts800_Daylight, his house grade; he asks
     "strength 50?", and the answer is yes);
   - day count vs title.
3. Script headings in the doc drift as he trims (17:39 → 17:23 → 16:07 on Vegas). Re-time them only if he
   is still recording; otherwise leave them.
4. Copyright: upload private or unlisted first and wait for YouTube's check (see §5.2).
5. Footage stays local until the video is **posted**, not just exported.

## 7. Combo LFV from shorts — the fine dining `1210` recipe (Dec 19 2026)
The creator: "the whole video e2e feels very cohesive with a strong narrative and joining animations and sound and
video together." Same shape for the next combos (Japanese fine dining `1219`, kaiseki, omakase…).

**Structure**: sizzle (15 × 1 s) → per stop: route-map clip (only when the neighborhood changes) → stop title card (name / full street address,
Michelin-star PNG overlay) → the stop, cut to its short's VO → rating card → … → last rating card (longer, carries
the close) → outro animation (map pull-back + final ranking + "Thanks for watching" / subscribe).
Scripts: `queue/plans/finedining_cut.py` (re-cut to the shorts' timing + VO pauses + music),
`finedining_fix_labels.py`, `finedining_swap_visuals.py` (re-renders in, ripples, stretches crossing music),
`finedining_michelin.py`, `finedining_outro.py`, `finedining_clicks.py`, `finedining_sound_fix.py`;
visuals in your own `{Map,Ratings}.html` (not included) → `render_html.py` → `Korean Fine Dining MP4s/`.

**Footage — keep, don't drop.** My re-cut fitted each section to the short's length and kept only a subset of
clips (Joo Ok 50/101, Oyatte 76/111); the creator put a lot of them back by hand. Default to *every* horizontal
clip from the meal: lengthen the section (VO pauses, slower pacing, music) instead of cutting clips, and never
drop clips silently — report "kept N of M" per stop and ask before going under ~90%. Also check for meal
clips outside the rough-cut window (arrival, exit shots) and vertical-only moments (Atomix chopstick roll).

**Labels — verify every one by frame.** Placing labels on "the horizontal clip shot nearest the short's
vertical clip" put fluke on the squid ink ball and foie gras on a tea bottle. After any (re)cut: contact
sheet per section with the label each clip sits under, fix by eye, drop labels whose dish has no footage
(fluke, foie gras), split umbrella labels (Oyatte "petit fours" → one label per dessert from the short).
Labels go by clip *file name* so they survive the creator's trims.

**VO spacing**: shorts' VO pieces are back-to-back (gap 0). Add 0.5 s between lines and 0.9 s where a new
dish starts (LA median 0.57 s, p75 1.27 s; ~82–90 % VO coverage). Stretch the footage with it.

**Rating card** (`Ratings.html`, `?n=k&t=ms`) — the final, simplified design the creator loved (Fable pass,
Dec 19; the first version "felt quite heavy with a ton of info and a bunch of different fonts"):
photo + **overall /10 as the single hero number**; name; area (one muted line); **superlative + one-line
reason** in gold italic ("The most OG" / "Kicked off NYC's Korean fine dining scene"); **Flavor /
Creativity / Hospitality** bars with a hairline then "Tasting menu · $X per person" as the last row;
leaderboard of rank · name · score only, current restaurant in pin-red. **Cut**: star row, "Highly
Recommend" verdict, Michelin line (stars live on title cards + maps), "RESTAURANT n OF 4", Korean name,
mini stars/areas in the board, Value. One family (system-ui), title-case labels, one italic accent, one
tracked-caps header. Teal gradient background like the maps (black felt harsh). Stars stay in the data
only as the ranking tiebreak (overall → stars → order shown).
Cards 1…n−1 are **6 s** (animation settles ~5 s; no dead air even when the card has no VO); the last card is
14 s for the close. **Scores must back the superlatives** — check before rendering (Oyatte "most creative"
needed the top Creativity score; the creator re-scored). Prices: Tock/official pages, state which course.

**Map transitions are a default now** (the creator, Dec 19: "i also like the map transition idea for future
videos"). Any multi-stop LFV (city vlogs, combos, road trips) gets a ~5.7 s route-map clip before each stop
**that is in a new neighborhood**. No map between two stops in the same area, like Dotonbori to Dotonbori (the creator, Dec 28);
cut straight across and still change the song. Remove extras with `capcut-edit/tools/drop_maps.py`. On the map, the
camera flies from the previous pin to the next, the new pin drops, the route draws, and a card shows the
stop. It also carries the next song's start and click. Build the map HTML for the city from `Korean Fine
Dining Map.html` (Manhattan) or `Korea Road Trip - Immersive v3.html` (country scale). Swap the stops,
coordinates, photos and labels, and render with `?stop=k`.

**Maps** (`Map.html`, `?stop=k`, `?outro=1`): photo card with the dish caption *on the photo*, price as its
own footer row, Michelin icons transparent (no cream halos), labels hidden when clipped by any edge or the
left panels. Run a design review (a Fable subagent caught 3 overlaps + clipped labels) and screenshot several
timestamps per clip before rendering.

**Title**: a long small line ("KOREAN FINE DINING") doesn't fit the Seoul "3 days in" slot — centre it in
his house font (RailroadGCC) above a bigger main word, hangul as a tilted signature; house drop shadow.
Mock it in HTML with the real font files over the actual frame first. Michelin PNG on title cards: y 0.2426,
scale 0.2 (his Holbox placement).

**Music + sound**: one song per stop, changing on the map clip (never mid-meal), click 0.3 s before each
change, Golden Hour only on the sizzle ([[golden-hour-sizzle-only]]). Sound check before export: music gaps
(the creator's sizzle trim left 0.5 s of silence), clicks on the changes, VO overlaps/past end, live-audio clips,
VO spread (`vo_level.py "<draft>"`), and audio running past the last clip (music ran 10 s over black → the
outro filled it).

**Queue / CapCut gotchas**: a queued edit applied while CapCut is closed can be lost if the creator then reopens and
saves an old in-memory state (the dessert labels vanished) — after he's been editing, re-verify recent edits.
`backup()` only keeps the oldest copy, and that got replaced; take a named snapshot
(`.<draft>.snapshot-MMDD`) before any rebuild, and carry the creator's manual edits over (his title tweak) instead
of overwriting them.

**Description**: ranking block (score · superlative · Michelin · price), chapters from the map clips, addresses.
Thumbnail check: price + Michelin count must belong to the same restaurant.

## Hand-off
Each pass: what changed (clip counts, minutes, text added), what's guessed, and what needs the creator
(names, reactions, rating). Title/description for YouTube at the end: chapters from the stop cards.
