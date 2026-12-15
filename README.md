# CapCut skills for Claude Code

[Claude Code](https://claude.com/claude-code) skills and tools for editing **CapCut desktop** drafts programmatically by rewriting their timeline JSON. I built them while editing my food and travel videos: vertical restaurant shorts (SFV) and long horizontal travel vlogs (LFV) shot on a DJI camera.

| Skill | What it does |
|---|---|
| [`capcut-edit`](skills/capcut-edit/SKILL.md) | The core: draft format notes plus tools to trim, mute, colour-grade, add captions, dish labels and star ratings, make 2-word TikTok-style subtitles from CapCut auto-captions, insert rendered clips, and render animated HTML to MP4 |
| [`raw-to-lfv`](skills/raw-to-lfv/SKILL.md) | Raw horizontal footage → a long-form vlog: assemble in capture order, read signs for names, add day cards, stop titles and dish labels, write the voiceover script, then the post-recording passes |
| [`lfv-to-sfv`](skills/lfv-to-sfv/SKILL.md) | Turn one stop from a recorded vlog into a vertical short that reuses the vlog's voiceover |

## Install

```bash
git clone https://github.com/jerryyyu/capcut-claude-skills
cp -R capcut-claude-skills/skills/* ~/.claude/skills/
```

Then ask Claude Code things like *"add dish labels to draft 0815"* or *"make a short for this stop from the vlog voiceover"*.

## Requirements

- macOS with **CapCut desktop** (verified on 9.0.0). Drafts live in `~/Movies/CapCut/User Data/Projects/com.lveditor.draft/`.
- Python 3.9+ (standard library only), plus `swiftc` (Xcode command line tools) for `sheet.swift`, `grab.swift` and `frames2mp4.swift`.
- Google Chrome, only for `render_html.py`.

## Before you use it

- **Quit CapCut before every write.** It rewrites drafts from memory and will overwrite your edits. The tools refuse to run while it's open; `capcut_queue.py` can hold edits until it closes.
- **Back up drafts.** The tools back up before saving, but CapCut's format is undocumented and may change between versions.
- **Templates come from your own drafts.** Text styles, the LUT grade and caption presets are cloned from existing drafts, which the code names by my draft names (e.g. `1024`, `1001`, `0730`). Point those at drafts of yours that already have the look you want.
- The skills encode my house style (fonts, sizes, positions, 1.2× voiceover). Change the numbers in `SKILL.md` to match yours.
- Some steps mention companion skills that aren't in this repo: a voice guide for scripts, and footage sync to an external SSD.

## License

MIT
