# Skill gotchas

- `references/platform-psp.md`: `pyeboot.decrypt` takes two paths, not bytes: `import pyeboot.decrypt;
  pyeboot.decrypt(eboot_path, elf_path)`.
- `references/platform-psp.md`: Level-5 PSP `IMGP` = tile table of 8x8 tiles that rebuilds a PSP-swizzled buffer
  (16x8-byte blocks); decoder in time-travelers-en `tools/level5.py`.
