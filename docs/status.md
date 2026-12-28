# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build pending. Phases 0-4 done.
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
- **Next (phase 5):** choose font and spacing, insert markers, cold boot, check which strings draw,
  measure every box with proof shots and pass `boxes.py`. Test pointer growth and every copy.
- **Before the phase 5 marker build:** the identity path retains the original DNS wrapper after proving the
  inner CPK is identical. Writing changed data, resizing and testing the edited build remain open. Preserve
  shared CPK offsets and alignment (`docs/re/disc.md`).
- **Debug tool gaps, needed before phase 8 QA (not for phases 3-7):**
  - Time travel chart boxes don't draw: their visited flag comes from play history (`docs/re/debug.md`). Set the flags
    (box `+0x5F`), or play a route that reaches boxes.
  - TT Phone mail, diary and call lists stay `???` until the TT Phone story advances.
  - The string viewer shows event strings only, not TIPS, TT Phone or chart text.
  - A failed QTE ends on a black screen with a SAVE badge in a warped game. Guess: the chart it should go to closes
    itself (same cause as above); try `!chart` first.
- **Machine:** other agents share it (their emulators can hold all 10 slots; `--jobs 3` is enough). Long runs go through
  `trail.py`, which keeps a shot and state per step.
- **Risks:** `tt1.flo` has fixed records. `tt1.scn` has packed strings with untested runtime limits.
  Save-title comparisons in Lua need coordinated handling. Fonts are subsets missing some ASCII.
  `avant_title.pmf` has burned-in Japanese subtitles.
- **Not checked:** keyboard input in the PPSSPP window (only scripted input, headless) and data precedence
  with an existing memory stick install. Without an install, renaming the disc DNS gave a black screen.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
