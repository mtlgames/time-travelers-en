# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translation pending. Phases 0-5 done.
- **Done:** phase 1 recon (`docs/re/`). Phase 2 debug tool: `tools/debug/warp.py` + `scenes.tsv` (67 scenes, all from a
  cold boot, `docs/re/debug.md`): every chapter opening, menus, time travel chart and its help, TT Phone, choices, 9 QTE
  kinds, ending and staffroll, string viewer (`warp.py string EVENT:INDEX`), `events.py` lists every event and string id,
  `bp.py` shows which code runs.
- **Phase 3 verified:** `tools/build.py` rebuilds all 38 CPKs and the 14-file ISO byte for byte from a fresh
  extraction. `build/time_travelers_en.iso` is still Japanese. SHA-1 matches `rom.sha1`, cold boot reaches the
  title menu. The phase check in `docs/status.json` uses a separate temporary ISO (about 3 minutes).
- **Phase 4 verified:** 940 JSON banks under `script/`. The fresh-disc gate in `docs/status.json` passed
  (19,659 text entries, 333 data rows, 19,908 distinct source positions, 47 copies). See `docs/re/text.md`
  for formats, pointer bases, shared strings, Lua byte lists, QTE answers and UTF-8 exceptions.
- **Phase 5 verified:** `python -X utf8 tools/marker.py check` passed (smoke and boxes, zero problems). It builds a separate
  `build/time_travelers_marker.iso` after unpack. 19,370 tags in 925 files, 37 measured groups.
  Native proportional fonts extended with ASCII. The signed executable and resized data install cold boot
  in PPSSPP. Routes and caveats in `docs/re/marker.md`. Tag lookup in `work/marker/index.tsv`.
  Marker SHA-1 `6e870a9ca52ae35e316e3ff850ca17b5708e3480`. Debug material only.
- **Next (phase 6):** read the skill's translation and graphics references. Set up batches and briefs.
  Filter via `marker.group` and `marker.unused` (289 extra exclusions beyond phase 4). Translate the
  diary date formats instead of the stored dummy titles. Use `docs/boxes.tsv`, `tools/widths.py` and
  the Lua control and variable rules before fitting real English. Keep the QA-only changes out of builds.
- **Debug tool gaps, needed before phase 8 QA (not for phases 3-7):**
  - Time travel chart boxes don't draw: their visited flag comes from play history (`docs/re/debug.md`). Set the flags
    (box `+0x5F`), or play a route that reaches boxes.
  - Use the marker debug paths for TT Phone mail, diary, TIPS, subtitles and credits as needed.
    The phone history list still needs a route with calls recorded.
  - The string viewer shows event strings only, not TIPS, TT Phone or chart text.
  - A failed QTE ends on a black screen with a SAVE badge in a warped game. Guess: the chart it should go to closes
    itself (same cause as above); try `!chart` first.
- **Machine:** other agents share it (their emulators can hold all 10 slots; `--jobs 3` is enough). Long runs go through
  `trail.py`, which keeps a shot and state per step.
- **Risks:** `tt1.flo` has fixed records. The marker proved growth but full English needs its own tests.
  Preserve ENDLESS save keys and the Time Stop delimiter. Audit moved CPK assets before release.
  `avant_title.pmf` has burned-in Japanese subtitles.
- **Not checked:** keyboard input in the PPSSPP window (only scripted input, headless) and data precedence
  with an existing memory stick install. Without an install, renaming the disc DNS gave a black screen.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
