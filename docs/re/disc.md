# Disc, containers, executable

`python -X utf8 tools/unpack.py` unpacks everything below into `work/extract/` (about 25 s).

| Item | Finding | State |
|---|---|---|
| `PSP_GAME/SYSDIR/EBOOT.BIN` | `~PSP` encrypted ELF, tag D91613F0 type 2. `pyeboot.decrypt(src_path, out_path)` gives the ELF. `BOOT.BIN` is all zeros. | verified: ELF magic, Japanese strings read as sentences |
| `PSP_GAME/USRDIR/TT1_PSP.CPK` | CRI CPK, 117 files with TOC: movies (`.pmf`), voice/music (`.acb`/`.awb`), 3 fonts, 4 menu textures, `psp/fix.xr` | verified: `cpk.py list`, every entry unpacked |
| `PSP_GAME/INSDIR/TT1MEM.DNS` | PGD, key_index 1, drm_type 1 (no game key). Plain data is a CPK with 2161 files: all scripts, text, menus, models, and 36 nested per-story CPKs (`psp/cpk/separate/*.cpk`) | verified: `tools/pgd.py` header MAC check passes, CPK parses, every entry unpacked at its stated size |
| CRILAYLA | used inside the nested CPKs (about 1500 entries); `unpack.unlayla` | verified: output sizes equal ExtractSize. No compressor yet: a rebuild stores replaced files plain |
| XPCK (`.xa .xc .xf .xk .xv .xr`) | `level5.py xpck`; u16 offsets x4, names block Level-5 compressed | verified: all survey files open |
| Level-5 compression | u32 size<<3 \| method: 0 raw, 1 LZ10, 2/3 Huffman 4/8, 4 RLE | verified by textures that decode to clean images (methods 1, 2); 3 and 4 only by not failing |

## Which copy the game reads

- guess: the game reads `TT1MEM.DNS` from the UMD when there is no data install, and the installed copy on the memory
  stick when there is one (the title menu offers データインストール). A patched disc therefore needs the DNS rebuilt,
  and the release README must say to delete old install data. Prove with a corrupt-and-boot test in phase 3.

## Growing files (free space)

No fixed banks: every container stores offsets and sizes in a table, so files can grow.

- ISO: `iso9660.patch` appends a file that no longer fits at the end of the image.
- CPK: `cpk.rebuild` rewrites the TOC offsets and sizes; 2048-byte alignment.
- PGD: size is in the encrypted descriptor and the block MAC table; `pgd.py` has `macs`/`seal`, but a writer for a
  changed size is still to be written and proven (phase 3). The keystream depends on position, so a file that moves
  inside the CPK re-encrypts differently and lands in the xdelta: keep unchanged files at their offsets and append
  replaced ones at the end (`platform-psp.md`).
- EBOOT: strings sit in NUL-terminated slots; a longer string needs relocation of its pointer (relocatable ELF).
  Re-sign with `pyeboot.sign`.

## Not yet checked

- Whether the EBOOT holds a table of file sizes or sector positions, or checksums of data files (grep the EBOOT for
  the originals' values before the first resize).
