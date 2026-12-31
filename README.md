# CapCut skills for Claude Code

[Claude Code](https://claude.com/claude-code) skills and tools for editing **CapCut desktop** drafts programmatically by rewriting their timeline JSON. I built them while editing my food and travel videos: vertical restaurant shorts (SFV) and long horizontal travel vlogs (LFV) shot on a DJI camera.

| Skill | What it does |
|---|---|
| [`capcut-edit`](skills/capcut-edit/SKILL.md) | The core: draft format notes plus tools to trim, mute, colour-grade, add captions, dish labels and star ratings, make 2-word TikTok-style subtitles from CapCut auto-captions, insert rendered clips, and render animated HTML to MP4. Also finds slowed or out-of-focus clips, swaps clips under a finished voiceover, grades footage but not rendered graphics, refits a short to its recorded voice, and sets each song a fixed level under the voice |
| [`raw-to-lfv`](skills/raw-to-lfv/SKILL.md) | Raw horizontal footage → a long-form vlog: assemble in capture order, read signs for names, add day cards, stop titles and dish labels, write the voiceover script, then the post-recording passes |
| [`lfv-to-sfv`](skills/lfv-to-sfv/SKILL.md) | Turn one stop from a recorded vlog into a vertical short that reuses the vlog's voiceover |
| [`audio-edit`](skills/audio-edit/SKILL.md) | Voiceover editing: cut raw recordings to the best takes, set speed, match levels line by line, space sentences and scene changes, and check the result |
| [`jolt-check`](skills/jolt-check/SKILL.md) | Finds camera jolts at the start and end of every clip in a draft and draws frame strips so you can confirm them. Read-only |
| [`video-check`](skills/video-check/SKILL.md) | A checklist for every video, from clips to export, with a read-only script that tests the measurable parts: missing footage, black gaps, jolts, blur, slow clips, voice speed and level, pauses, and music balance |

## Install

```bash
git clone https://github.com/jerryyyu/capcut-claude-skills
cp -R capcut-claude-skills/skills/* ~/.claude/skills/
```

Then ask Claude Code things like *"add dish labels to draft 0815"* or *"make a short for this stop from the vlog voiceover"*.

## Requirements

- macOS with **CapCut desktop** (verified on 9.0.0). Drafts live in `~/Movies/CapCut/User Data/Projects/com.lveditor.draft/`.
- Python 3.9+ (standard library only), plus `swiftc` (Xcode command line tools) for the Swift helpers. `jolt-check` and `sheet.sh` compile theirs on first use, as does `blur_check.py`; build the others once:
  ```bash
  cd ~/.claude/skills/capcut-edit/tools
  mkdir -p bin
  for t in grab voice_isolate; do swiftc -O $t.swift -o bin/$t; done
  swiftc -O frames2mp4.swift -o frames2mp4
  swiftc -O -parse-as-library transcribe.swift -o transcribe   # macOS 26+ (on-device speech)
  ```
- Google Chrome, only for `render_html.py`.

## Before you use it

- **Quit CapCut before every write.** It rewrites drafts from memory and will overwrite your edits. The tools refuse to run while it's open; `capcut_queue.py` can hold edits until it closes.
- **Back up drafts.** The editing tools save a copy to `~/Movies/CapCut Backups/` first (CapCut lists anything inside its drafts folder as a draft; `tidy_backups.py` moves old copies out). Most only preview until you add `--apply`. Still, CapCut's format is undocumented and may change between versions.
- **Templates come from your own drafts.** Text styles, the LUT grade and caption presets are cloned from existing drafts, which the code names by my draft names (e.g. `1024`, `1001 (2)`, `0730`, `1018 (17)`). Point those at drafts of yours that already have the look you want.
- The skills call me "the creator" and encode my house style (fonts, sizes, positions, 1.2× voiceover). Change the numbers in `SKILL.md` to match yours.
- Scripts in `audio-edit/examples/` were each written for one of my drafts. Copy the pattern; don't run them as they are. Paths under `queue/plans/` are my one-off scripts and aren't included.
- Some steps mention companion skills that aren't in this repo: a voice guide for scripts, and footage sync to an external SSD.

## License

MIT
