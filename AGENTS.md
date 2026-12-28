# Time Travelers (PSP) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json). `python tools/skill.py` prints its folder; `python tools/skill.py X.py ...` runs one of its scripts. Read its SKILL.md before ROM, text or QA work; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py` -> build/time_travelers_en.iso, the English disc (`tools/translate.py [--no-movies]`); gate: `tools/phase7.py`
- Markers:  `python -X utf8 tools/marker.py check` after unpack (separate debug ISO and width gate, `docs/re/marker.md`)
- Identity: `python -X utf8 -m pytest -q -s tests/test_identity.py` (fresh temporary build and byte comparison)
- Check:    `python -X utf8 tools/check.py` (tests + lint; the pre-commit hook runs this)
- Unpack:   `python -X utf8 tools/unpack.py` (disc data into `work/extract/`; needs `requirements.txt`)
- Extract:  `python -X utf8 tools/extract.py` after unpack (missing banks only). Verify: `python -X utf8 -m pytest -q -s tests/test_extract.py`
- Smoke:    `python -X utf8 tools/smoke.py [ISO]` (cold boot to the title menu; boots the original while there is no build)
- Emulator: `python -X utf8 tools/skill.py emu.py <iso> --out work/qa/<name> --route-str "2550 -;6 circle;240 -" --sheet` (never pipe it: the exit code is the result)
- Debug:    `python -X utf8 tools/debug/warp.py go EVENT` | `string EVENT:INDEX` | `regen tools/debug/scenes.tsv` (no user saves needed)
- Text:     `python -X utf8 tools/batches.py check` | `lint` | `fix FILE.tsv --since none [--dry]` (id, tab, English: the way to change `script/`)
- Review:   `python -X utf8 tools/review.py batches|story|verdicts` (codex; its docstring has the steps after a text change), `tools/findings.py` to judge
- Graphics: `python -X utf8 tools/gfx.py check|draw` (`gfx/*.tsv`); movies: `tools/movie.py check|sheet` (`gfx/movies.tsv`, `gfx/previews.tsv` via `tools/tilt.py`)
- Try art:  `python -X utf8 tools/gfx_disc.py --movies` -> build/time_travelers_gfx.iso (original text, English graphics)
- QA:       `python -X utf8 tools/phase8.py tour [PART]` films the built disc, `phase8.py sheets` lists what to review, `phase8.py` is the gate
- Phase 6:  `python -X utf8 tools/phase6.py` (script, review, graphics and movies in one gate)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; written in phase 9; never publish without the user)
- Fresh clone: `git config core.hooksPath tools/hooks`

## Paths
- Original disc: `rom/Time Travelers.iso` (NPJH50597, disc version 1.04; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: PPSSPP v2.0.2 in `tools/ppsspp/` for playing (https://github.com/hrydgard/ppsspp/releases/download/v2.0.2/PPSSPP-v2.0.2-Windows-x64.zip); QA runs use the shared PPSSPPHeadless fork qa-4 (`tools/skill.py fetch_emu.py ppsspp-headless`). Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the types shipped by the plugin as `translate-retro-game:<type>` (translator, reviewer, visual-qa, playtester, graphics; `.codex/agents/`, `.opencode/agents/` elsewhere), never general-purpose. Independent reviews go through codex (`tools/skill.py review_agent.py`).
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Circle confirms; Start does nothing on the title screen. Every run without a memstick shows the data-install notice first.
- Run slow independent jobs side by side, but no more emulators or whole-image jobs at once than memory allows (the image is 1.2 GB).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
