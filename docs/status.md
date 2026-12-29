# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release, not started. Phases 0-8 done.
- **Build:** `python -X utf8 tools/build.py` -> `build/time_travelers_en.iso` (script, font, code patches in
  `tools/patches.py`, graphics, movies). The same sources give the same bytes. Gate: `python -X utf8 tools/phase7.py`.
  Close the emulators before a build: a locked image keeps its old content and only the log says so. Keep 5 GB of disk free.
- **QA (phase 8):** `python -X utf8 tools/phase8.py` is the gate, its docstring has the steps. Films in `work/qa/`
  (not in git): every story line and every other string in its own box, 447 TIPS, the menus and phone, all events with
  redrawn pictures, the 67 debug scenes. Verdicts from codex in `work/qa/verdicts/`, own rulings with the reason in
  `judged.tsv` there. They hold for the disc they were made on: after a change that alters the ISO run the tours and
  `phase8.py sheets` again; sheets with the same pixels keep their verdict.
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

## Next: phase 9

- Copy `assets/release.py` of the skill to `tools/release.py` and fit it (it does not exist here yet); set the check of
  phase 9 in `docs/status.json` to the real version.
- Agent playtest of every chapter on the release candidate, 4 page screenshots in `docs/screenshots/`, README with the
  base image's hashes, a patch that carries no original data (`patchaudit.py`; the EBOOT is rebuilt from the user's own).
- Never publish: the run ends at a built and verified release zip.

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
- **Waiting on the user:** nothing blocking. Rulings D10-D29 in `docs/decisions.md` are the agent's defaults: change any. Worth a
  look: "Cast" for the TIPS category キャラ (D22), the last phone scene, whose Japanese was written down by speech recognition
  (D25), and Japanese that stays as scenery (street and parking signs, the hero's emblem, the red warning
  monitors in the prologue movie: `docs/re/graphics.md`, "Kept as is").
