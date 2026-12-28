# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next; phases 0 (setup) and 1 (recon) are done. No build yet.
- **Done:** disc fully unpacked (`tools/unpack.py`: PGD data archive, nested CPKs, CRILAYLA, EBOOT decrypt), cfg.bin and
  XPCK/IMGP readers, text census (~700k Japanese characters with ruby markup: story events 370k, TT Phone 185k, TIPS
  96k), graphics-text survey (`docs/re/graphics.md`). Original disc boots with `tools/smoke.py`.
- **Next (phase 2):** find how to warp to any scene. Leads: `mem/psp/script/tt1.flo` (flow chart, scene ids such as
  `P01A_0010`), `tt1.scn`, the plain-text Lua under `psp/script/lua/` (menus, `flag.lua`, `end_game.lua`; a changed
  script could start any scene), and the time travel chart itself (a save with every node open).
- **Risks found in recon:** the data archive must be re-encrypted as PGD with a new size (writer not written);
  `tt1.flo`/`tt1.scn` use fixed-size string buffers; fonts are subsets missing some ASCII; `avant_title.pmf` has
  burned-in Japanese subtitles.
- **Not checked:** keyboard input in the PPSSPP window (only scripted input, headless); which copy of the data the game
  reads (disc or memory stick install).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
