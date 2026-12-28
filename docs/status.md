# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon is next; phase 0 (setup) is done. No build yet.
- **Done:** repo wired (hooks, `rom.sha1`, skill link), PPSSPP and xdelta3 fetched, guard hook blocks its canary in session, original disc boots to the title menu with `tools/smoke.py` and takes input in PPSSPPHeadless.
- **Next:** recon. The disc holds `PSP_GAME/USRDIR/TT1_PSP.CPK` (467 MB, CRI archive), `PSP_GAME/INSDIR/TT1MEM.DNS` (592 MB, data-install copy) and an encrypted `EBOOT.BIN`. The two Japanese boot warnings, the install notice and the title menu are already visible in the first 45 seconds.
- **Not checked:** keyboard input in the PPSSPP window (only scripted input, headless).
- **Open bugs:** none.
- **Waiting on the user:** nothing.
