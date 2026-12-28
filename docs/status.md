# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool works; the time travel chart is the one screen it cannot reach. Phases 0-1 done. No build yet.
- **Done:** phase 1 recon (see `docs/re/`). `tools/debug/warp.py` + `scenes.tsv` (`docs/re/debug.md`): warp to any
  story event from a cold boot, title/load/mode-select/TT Phone/main-menu screens, ending and staffroll, string viewer
  (`warp.py string EVENT:INDEX`), `events.py` lists every event and string id.
- **Next (phase 2, to close it):**
  1. Reach the time travel chart (facts and addresses: `docs/re/debug.md`). Untried ideas, cheapest first: (a) finish
     the prologue from a real new game so the game sets the chart up itself; its rotation QTE (`いまあれを解除しろ`)
     beat D-pad and analog circles, so try editing `qte_renda.lua`'s text in RAM before it is parsed, or check that
     `input.analog.send` reaches `_Control`; (b) diff the play data of a warped game and one that finished the
     prologue; (c) in `work/states/chart_black.ppst`, sample `hle.backtrace` of `user_main` to see what it waits on;
     (d) open the same scene in the GUI PPSSPP to rule out the headless build.
  2. Fix the TT Phone rows: `ttp_home.png` shows a story choice and `ttp_intro.png` a cutscene, not the phone. Re-route
     them (`trail.py` shows each step) and add the mail and diary lists. 8 QTE kinds are now rows and pass.
  3. Look at every proof shot again (menu rows have proof `-`, so the shot is their only evidence), then run the check
     in `status.json` in one go (background it) and flip phase 2.
- **Machine:** other agents share it; with their jobs running an emulator can crawl for an hour with no output. Long
  runs go through `trail.py`, which keeps a shot and state per step.
- **Then (phase 3):** identity build. The data archive must be re-encrypted as PGD with a new size (writer not written).
- **Risks:** `tt1.flo`/`tt1.scn` use fixed-size string buffers; fonts are subsets missing some ASCII;
  `avant_title.pmf` has burned-in Japanese subtitles. Other agents' emulators share this machine: runs can queue for a
  slot, and `--jobs 3` is enough.
- **Not checked:** keyboard input in the PPSSPP window (only scripted input, headless); which copy of the data the game
  reads (disc or memory stick install).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
