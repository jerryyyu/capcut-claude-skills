---
name: audio-edit
description: Edit the voiceover audio in Jerry's CapCut drafts the way he approved on the Mexico City video - cut raw recordings to the best takes, set 1.1x (long) or 1.2x (shorts), match levels line to line, denoise, and space the lines so sentences and scene changes breathe. Use when Jerry says "edit the audio", "clean up the voiceover", "trim the VO", "too tight / needs more spacing", "volumes don't match", "put it all on one track", or drops raw recordings into a draft.
---

# /audio-edit - voiceover editing in CapCut drafts

Built from `1214 (2)` (Mexico City, Dec 2026), where Jerry said the audio edits were "very good". Draft reading and writing
goes through [[capcut-edit]] (`tools/draftlib.py`, `tools/transcribe`, `tools/capcut_queue.py`). Scripts: [[jerry-voice]].

## Golden rules
1. CapCut must be quit before every write (`pgrep -x CapCut` right before). If it's open, queue the script and say so.
2. Timestamped snapshot of the draft first. Trash snapshots only when Jerry says so.
3. Jerry edits drafts by hand. Find segments live by file name, text or id, change only what was asked, and stop if that
   stretch changed since you looked. Never re-run a whole rebuild.
4. Never cut a word. Snap each cut to the quietest point near it, then transcribe the edited mix, not the raw file.
5. Don't invent or reorder what he said. If a line is missing or garbled, tell him which one to re-record.

## Settings
| | Long video | Short |
|---|---|---|
| Speed | 1.1x | 1.2x |
| Level | measured gain per line, all lines at the draft's median | same (older recordings: 3.16) |
| Denoise | on for every line | on |
| CapCut normalize / Enhance voice | off (normalize drifts on split clips; he dislikes Enhance) | off |
| Music under voice | -10 dB (0.3162) | - |

Timeline length = source length / speed. Set both `segment.speed` and its `materials.speeds` entry.

## Spacing (Jerry's own numbers, measured from his edits)
| Between | Quiet |
|---|---|
| Two sentences in a scene | 0.7-0.9 s |
| A sentence and its "and..." / "which..." continuation | ~0.3 s |
| Last word -> scene change (map, new stop, hotel -> street) | ~1.0 s |
| Scene change or title -> first word | ~0.7 s |
| Longest gap with nothing to hear | ~1.5 s, unless live audio or a drink/dish moment fills it |

- To make room: lengthen the clip from its own footage first, then slow it (no lower than 0.5x on 60 fps clips).
  To close a long gap: shorten the clip, don't drop it.
- When a stretch changes length, move everything after it by the same amount (music, clicks, titles, grade).
- If he has already tightened a gap inside a scene, leave it.

## Workflow
1. **Listen.** `tools/vo_report.py "<draft>" --raw <recording.aac>` lists speech spans; `../capcut-edit/tools/transcribe <file>`
   gives words with times. Mark repeated takes and dead air. Default to the last complete take.
2. **Cut and place.** One segment per sentence, on the existing VO track, anchored to the clip it describes.
   Pattern: `examples/cut_raw_vo.py`.
3. **Level.** Loudness of the used part of each line -> one gain per line. Pattern: `examples/level_vo.py`.
4. **Space.** Within scenes: `examples/space_lines.py`. Around scene changes: `examples/scene_change_space.py`.
5. **Music.** Songs change on the map, with a mouse click ~0.36 s before. "Golden Hour" only under the opening sizzle.
   Never "Soul Instrumental Music" (7449267683298265097) or "Instrumental Inspirational Piano Background"
   (7378289089068271635); both drew copyright claims. Mute shop/cafe audio that has music playing.
   **Match songs by what plays, not the volume number.** CapCut normalize on a song is real (measured in the `1208` export):
   it plays at -23 LUFS + volume, so 0.3162 = -33. Castle in the Sky, Mahogany Moon and Blue Moon often have no normalize
   entry (`materials.loudnesses`) and play ~8 dB louder at the same number; use ~0.13-0.14 there.
   Live clip sound under voice: bring louder clips down to about -47 dB (RMS x volume), never up.
6. **Check.** `tools/vo_report.py "<draft>" [--from S --to S]` flags tight and long gaps, uneven levels, wrong speeds and
   banned music. Add `--wav out.wav`, transcribe it, and compare with the script word for word.
7. **Hand off.** What was cut (takes, seconds), gaps before and after, new length, anything to re-record, and whether the
   edit is applied or still waiting for CapCut to close.

The example scripts are written for one draft each. Copy the pattern into a new file in `../capcut-edit/queue/plans/`; don't run them as they are.

Copying recorded voice between drafts also needs the `.aac` files in the new draft's `audio_record/`, or CapCut shows
"media not found". Pattern: `../capcut-edit/queue/plans/korea_vo_sfv_16_20.py`.
