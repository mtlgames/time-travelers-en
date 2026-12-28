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
