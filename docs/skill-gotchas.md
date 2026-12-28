# Skill gotchas

- `references/pipeline.md` Extract — a byte-exact Shift-JIS roundtrip hid seven UTF-8 PSP utility errors behind hex escapes. Inspect every escape and check other encodings.
- `references/platform-psp.md` — scan Lua `string.char(0xNN,...)` lists and `.qte` scripts too. Both contain menu or choice text on this disc.

- `references/platform-psp.md`: `cpk.rebuild` duplicates shared TOC extents and omits pre-ETOC padding on Time Travelers. Group by offset and align the ETOC (see `tools/build.py`).

- `references/platform-psp.md`: `pyeboot.decrypt` takes two paths, not bytes: `import pyeboot.decrypt;
  pyeboot.decrypt(eboot_path, elf_path)`.
- `references/platform-psp.md`: Level-5 PSP `IMGP` = tile table of 8x8 tiles that rebuilds a PSP-swizzled buffer
  (16x8-byte blocks); decoder in time-travelers-en `tools/level5.py`.
- `references/platform-psp.md`: `psp.py`'s 30 s WebSocket timeout fails runs on a machine full of other emulators; set
  `run.ws.s.settimeout(180)` and advance in short `run_to` hops.
- `references/emulator-qa.md`: PSP has no `scene_states.py`; a warp tool can drive `psp.Run` directly (time-travelers-en
  `tools/debug/warp.py`: scene list, RAM proof, shot and state per scene).
- `references/platform-psp.md`: `psp.Run.run_to` resumes past breakpoints silently; to see hits, loop on
  `cpu.status`/`cpu.runUntilTime` yourself and read `pc` at each stop.
- `references/platform-psp.md`: PPSSPPHeadless's debugger can patch EBOOT code in RAM (`memory.write`; it takes effect)
  and stop on data (`memory.breakpoint.add` with address, size, read/write), which finds the code behind a screen that
  closes itself (time-travelers-en `tools/debug/bp.py`).
- `references/platform-psp.md`: rea has no MIPS provider on Windows; dump user RAM (relocations applied) and read it
  with capstone (time-travelers-en `tools/debug/mipsre.py`).
- `references/platform-psp.md` Level-5 IMGP 512-wide 4bpp pages have 128 bytes of tile indices per **eight** rows. Using that as a row stride rendered vertical stripes.
- `references/platform-psp.md` TT1 uses a full-width space to split a title, and the dialogue parser consumes bare ASCII <. Preserve the separator and alias literal angle brackets.
- `references/emulator-qa.md` A PPSSPP debugger session can keep logging after an invalid read. Record the PID and add a wall timer to custom routes even with socket timeouts.
- `references/pipeline.md` A TIP resource can hide the first lines of an otherwise valid message. Keep the directive and reserve the image rectangle when generating markers.
- `references/emulator-qa.md` Shorter markers changed when Time Stop was ready. Wait for the Hint button or an extra Circle press can miss the entire screen.
- `references/pipeline.md` The repo's `skill.SCRIPTS` is a string. Convert it to a Path before joining script names with the slash operator.
