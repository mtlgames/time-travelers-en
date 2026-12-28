# Skill gotchas

- `references/platform-psp.md`: `pyeboot.decrypt` takes two paths, not bytes: `import pyeboot.decrypt;
  pyeboot.decrypt(eboot_path, elf_path)`.
- `references/platform-psp.md`: Level-5 PSP `IMGP` = tile table of 8x8 tiles that rebuilds a PSP-swizzled buffer
  (16x8-byte blocks); decoder in time-travelers-en `tools/level5.py`.
- `references/platform-psp.md`: `psp.py`'s 30 s WebSocket timeout fails runs on a machine full of other emulators; set
  `run.ws.s.settimeout(180)` and advance in short `run_to` hops.
- `references/emulator-qa.md`: PSP has no `scene_states.py`; a warp tool can drive `psp.Run` directly (time-travelers-en
  `tools/debug/warp.py`: scene list, RAM proof, shot and state per scene).
