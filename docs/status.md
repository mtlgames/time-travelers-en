# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9 done. v1.0 published 2026-12-30: https://github.com/mtlgames/time-travelers-en/releases/tag/v1.0
- **Build:** `python -X utf8 tools/build.py` -> `build/time_travelers_en.iso` (1,181,642,752 bytes, CRC32 `3B6BD52B`,
  SHA-1 `b18d50a13b94c10a586b26178b7bbf2bbb95e997`; script, font, code patches in `tools/patches.py`, graphics, movies).
  All ISO files (`TT1_PSP.CPK`, `TT1MEM.DNS`, `EBOOT.BIN`) and all 36 nested CPKs keep their original offsets. Gate:
  `python -X utf8 tools/phase7.py`. Close the emulators before a build: a locked image keeps its old content and only
  the log says so. Keep 5 GB of disk free.
- **Release (phase 9):** `python -X utf8 tools/release.py --version 1.0 --force` exits 0 -> `release/Time_Travelers_EN_v1.0.zip`
  (`Time_Travelers_EN_v1.0.xdelta` 76.5 MB + `README.md` with base/patched hashes). `patchaudit.py` passes (75.8 MB carried:
  50.7 MB repainted `.pmf` movies per D15, 21.3 MB changed scripts/fonts/art + PGD MAC table in `TT1MEM.DNS`, 3.8 MB signed
  `~PSP` `EBOOT.BIN`; 0 MB carried verbatim; D30). Patch re-applied cleanly to a clean dump with `-B 67108864` and compared
  byte-for-byte equal. Four page screenshots committed in `docs/screenshots/`. Full-chapter agent playtests ran 278 steps
  across 9 sessions (`work/playtest/01_cold_prologue` through `09_final_m07`, incl. cold boot, menus, Prologue `A01`, Hours
  14:00-19:00 across all 5 leads, Final Chapter `M07`, and TT Phone); caught and fixed 2-4 frame Japanese fade leaks in
  `TTP_Opening.pmf` (`gfx/movies.tsv`), re-checked in-game (`work/playtest/08_ttp_recheck`), all items resolved in `docs/bugs.md`.
- **QA (phase 8):** `python -X utf8 tools/phase8.py` is the gate, its docstring has the steps. Films in `work/qa/`
  (not in git): every story line and every other string in its own box, 447 TIPS, the menus and phone, all events with
  redrawn pictures, the 67 debug scenes. Verdicts from codex in `work/qa/verdicts/`, own rulings with the reason in
  `judged.tsv` there. `tools/phase8.py sheets` (or `combine`) also merges the 5 per-part manifests into
  `work/qa/manifest.tsv` (1,823 sheets) so `qa_gate.py check work/qa/manifest.tsv work/qa/verdicts` and release hooks
  cover all visual QA sheets. They hold for the disc they were made on: after a change that alters the ISO run the tours
  and `phase8.py sheets` again; sheets with the same pixels keep their verdict.
- **Stress cases** are set in RAM, not from a save: full lists (447 of 447 TIPS, every Time Stop, every folder), the longest
  string of each box, the counters (`tools/debug/stages.py`, `menutour.py`). No user save is needed.
- **Phase 7 gate, after a change:** it reads the program back from the disc (`tools/eboot_ranges.txt`: add a range with each
  new EBOOT patch), pins the changed Lua lines (`tools/code_edits.txt`; `python -X utf8 tools/disc_check.py pin` after a
  patch) and fails on unlisted Japanese (`tools/jp_known.tsv`, one row per use: when a record or Lua line moves, move its
  row and check the reason still holds). `%s`/`%d` widths are in `tools/reserve.py`.
- **Text changes** make reviews stale (`tools/phase6.py` then fails on review coverage): the steps are in the docstring of
  `tools/review.py`.
- **Earlier phases:** debug tool `tools/debug/warp.py` + `scenes.tsv`; boxes `tools/marker.py`, `docs/boxes.tsv`,
  `docs/re/marker.md`; script `script/*/*.json` (19,370 entries, `en`), `tools/gametext.py` makes the game's string;
  graphics `gfx/*.tsv` + `tools/gfx.py`, survey in `docs/re/graphics.md`; movies `tools/movie.py`, cache `work/mov/cache`.

## Next

- The disk was cleaned after the release (`clean.py`): `work/extract`, the movie cache and `tools/ppsspp` are gone. Before
  new work: `fetch_emu.py ppsspp`, `tools/unpack.py`, `tools/build.py`. QA records are kept, and `build/time_travelers_en.iso`
  was made again from the released patch (`qa_gate.py` reads it).
- Bug reports from players (GitHub issues). Not tested on real PSP / PS Vita (Adrenaline) hardware.
- The v1.0 zip's README lacks the two known issues of D31 (the repo README and release notes have them);
  `docs/release/README.md` has them for the next version.

## Not seen on screen

- A date call of the TT Phone (`sp_d*`): the phone's debug menu does not connect one. The patch that hides the staff notes in
  them (D27) is checked in the code and data only. Its other calls run through the same code and were filmed.
- The overlays `ef_A01A_0030_*` (`docs/re/graphics.md`), boxes on the Time Travel Chart (their visited flag comes from play
  history, `docs/re/debug.md`; their titles were seen in the string viewer) and with them its four redrawn pictures
  (`gfx/chartpics.tsv`, looked at as drawn only).
- An existing memory stick install next to this disc; keyboard input in the PPSSPP window.

## Minor, open

- TIPS beside a picture are not balanced: `TIP011` 000050 ends on "sky." alone, `TIP113` 000050 on "out."
- TIPS "By Name" sorts by Japanese reading order.
- In a warped game a failed QTE ends on a black screen with a SAVE badge (guess: the chart it should go to closes itself).

## Standing notes

- **Machine:** other agents share it: emulators fill the slots and memory runs out. `EMU_SLOTS=18`, `--jobs 4`, and no movie
  render beside other big jobs. A new image is slow for its first minutes while the virus scanner reads it. Never edit
  `tools/debug/*.py` while a tour runs: each part starts them fresh. All parts side by side take 1.5 to 3 hours on the shared
  machine, nearly all of it the 200 art scenes: split them over two `arttour.py` processes, and collect every fix first.
  Below about 1 GB of free memory emulators fail to start ("debugger port never opened"): fewer jobs, then only the scenes
  whose build (last column of `work/qa/art.manifest.tsv`) is not the disc's SHA-1.
- **codex reviews:** run `export PATH="$PWD/tools/codex:$PATH"` first: that wrapper starts no MCP server of the user's codex
  settings and ends a call that hangs (`CODEX_LIMIT`, 600 s). Several chunk files side by side, `--jobs 3` each.
- **Waiting on the user:** nothing blocking. Rulings D10-D30 in `docs/decisions.md` are the agent's defaults: change any
  (including D30 raising `MAX_CARRY_MB` to 80 for the 13 repainted movies). Worth a look: "Cast" for the TIPS category
  キャラ (D22), the last phone scene, whose Japanese was written down by speech recognition (D25), and Japanese that stays
  as scenery (street and parking signs, the hero's emblem, the red warning monitors in the prologue movie:
  `docs/re/graphics.md`, "Kept as is"; the monitors are ruled in D31). Real PSP/Vita hardware testing is left to the owner.
