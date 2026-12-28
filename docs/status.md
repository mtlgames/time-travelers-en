# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool works; the time travel chart is the one screen it cannot reach. Phases 0-1 done. No build yet.
- **Done:** phase 1 recon (see `docs/re/`). `tools/debug/warp.py` + `scenes.tsv` (`docs/re/debug.md`): warp to any
  story event from a cold boot, title/load/mode-select/TT Phone/main-menu screens, ending and staffroll, string viewer
  (`warp.py string EVENT:INDEX`), `events.py` lists every event and string id.
- **Next (phase 2, to close it):**
  1. Reach the time travel chart. From the main menu after a warp it returns at once; after a bad end it stays black
     with a SAVE badge. Guess: a warp leaves the chart with no visited nodes. Try: find the chart's node flags in the
     play data (RE `GetTimeChartResult` / the chart loop in the EBOOT, or diff play data across a natural chapter end),
     or finish the prologue from `A01A_0000`. The prologue's rotation QTE (`いまあれを解除しろ`) still loops: analog
     circles and D-pad circles both failed (`qte_renda.lua` `_Control` reads the analog stick).
  2. Add scenes for the other QTE kinds (`qte_*.lua`: command, douji, four, renda, rhythm, select, timing) and the
     TT Phone mail and diary lists. Look at each proof shot (`work/states/<name>.png`): menu rows have proof `-`, so
     the shot is their only evidence. All 55 current rows were reached and their shots looked at, over several partial
     runs.
  3. Run the check in `status.json` in one go (background it: over 10 minutes on a busy machine) and flip phase 2.
- **Then (phase 3):** identity build. The data archive must be re-encrypted as PGD with a new size (writer not written).
- **Risks:** `tt1.flo`/`tt1.scn` use fixed-size string buffers; fonts are subsets missing some ASCII;
  `avant_title.pmf` has burned-in Japanese subtitles. Other agents' emulators share this machine: runs can queue for a
  slot, and `--jobs 3` is enough.
- **Not checked:** keyboard input in the PPSSPP window (only scripted input, headless); which copy of the data the game
  reads (disc or memory stick install).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
