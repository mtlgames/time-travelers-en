# Time Travelers English translation

Unofficial English fan translation of **Time Travelers** (PSP, Level-5, 2012): the source text, graphics, and tools
that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own unmodified dump of the Japanese PSP UMD (`NPJH50597`, disc version 1.04).

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue & story (all 35 chapters, choices, recaps, endings) | Translated |
| Menus, TIPS (447 entries), Help, Options, Time Stop List, Time Travel Chart | Translated |
| TT Phone (post-game calls, mail, diary, Net TIPS, dress-up, farewell scene) | Translated (subtitles on by default; unsubtitled final scene subtitled) |
| Title buttons, UI graphics, QTE banners, TV captions, story art, flashbacks, TIPS pictures, readable 3D props | Translated (official `TIME TRAVELERS` logo with katakana subtitle and 3D world-art scenery signs kept as original) |
| Movies (13 `.pmf` videos with burned-in Japanese, incl. prologue and chapter previews) | Repainted in English |
| Credits roll (main story & TT Phone) | Translated |
| Voice acting | Original Japanese audio with English subtitles |
| PSP system dialogs (save/load confirmation, keyboard) | Firmware-controlled (follows console/emulator language) |

### Base ISO

Apply the patch only to an unmodified Japanese UMD ISO dump (`NPJH50597`, disc version `1.04`; Redump: *Time Travelers (Japan)*):

- **Size:** `1,176,698,880` bytes
- **CRC32:** `437A389A`
- **MD5:** `ff66a1628385c829812983d319c5c92b`
- **SHA-1:** `e8b6a6fdab73b50948c57818b127cb9b36b87caa`

### Emulator, cold boot & Data Install notes

- **Tested in PPSSPP only** (PPSSPP v2.0.2 / PPSSPPHeadless qa-4 on Windows, default settings, no texture packs or cheats). Real PSP / PS Vita (Adrenaline) hardware has not been tested yet, though the patch ships a signed `~PSP` EBOOT and keeps all changes inside the ISO.
- **Cold-boot the patched ISO.** Do not load savestates taken on the Japanese disc or an earlier patch version.
- **Data Install:** If you previously installed data from the Japanese disc to your Memory Stick, remove that installed data before playing (or re-install from the patched ISO) so the game does not read the old Japanese files.

### Known issues

- TIPS "By Name" sorts in the original Japanese reading order.
- About 35 TIPS list titles and ~40 fixed-box lines are condensed to fit their original single-line or two-row boxes (`docs/polish.md`, D18); two picture-beside-text TIPS (`TIP011`, `TIP113`) end on a single orphan word.
- The final TT Phone farewell scene (35 voice clips, unsubtitled in the Japanese game) was subtitled from speech-recognized Japanese transcripts checked for sense (D25); corrections from Japanese speakers are welcome.
- The red warning monitors in the opening movie still show Japanese under their English headline, and the Text Log puts spoken lines in Japanese brackets (`「」`) (D31).
- See [Issues](../../issues) for any newly reported bugs.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Redrawn texture and movie subtitle definitions (`*.tsv`). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, QA, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+ (`pip install -r requirements.txt`) and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/time-travelers-en
cd time-travelers-en
# copy your dump to: rom/Time Travelers.iso
#   (1,176,698,880 bytes, SHA-1 e8b6a6fdab73b50948c57818b127cb9b36b87caa; the build refuses any other dump, see rom.sha1)
python -X utf8 tools/unpack.py                         # unpack disc into work/extract/
python -X utf8 tools/build.py                          # -> build/time_travelers_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Credits

- **Fonts:** Fira Sans, Anton, Patrick Hand, and PT Serif (SIL OFL 1.1; see `docs/fonts.md`), plus original PSP font metrics.
- **Name romanization reference:** Character spellings align with the 2025 3DS fan translation where applicable (no script text was reused).
- **AI assistance:** This translation was produced with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by Google). Corrections and playtest reports are very welcome.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Level-5's and is included only so
the translation can be checked against it. Time Travelers is (c) Level-5; this project is not affiliated with them.
Unofficial fan translation — do not share pre-patched ROMs or ISOs.
