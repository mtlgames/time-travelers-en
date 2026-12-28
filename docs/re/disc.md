# Disc, containers, executable

`python -X utf8 tools/unpack.py` unpacks everything below into `work/extract/` (about 25 s).

| Item | Finding | State |
|---|---|---|
| `PSP_GAME/SYSDIR/EBOOT.BIN` | `~PSP` encrypted ELF, tag D91613F0 type 2. `pyeboot.decrypt(src_path, out_path)` gives the ELF. `BOOT.BIN` is all zeros. | verified: ELF magic, Japanese strings read as sentences |
| `PSP_GAME/USRDIR/TT1_PSP.CPK` | CRI CPK, 117 files with TOC: movies (`.pmf`), voice/music (`.acb`/`.awb`), 3 fonts, 4 menu textures, `psp/fix.xr` | verified: `cpk.py list`, every entry unpacked |
| `PSP_GAME/INSDIR/TT1MEM.DNS` | PGD, key_index 1, drm_type 1 (no game key). Plain data is a CPK with 2161 files: all scripts, text, menus, models, and 36 nested per-story CPKs (`psp/cpk/separate/*.cpk`) | verified: `tools/pgd.py` header MAC check passes, CPK parses, every entry unpacked at its stated size |
| CRILAYLA | 1,512 distinct compressed blocks across all CPKs, including the UMD's `psp/fix.xr`; `unpack.unlayla` | verified: unpacked sizes equal ExtractSize. The identity build compares the unpacked bytes before reusing each stored block |
| XPCK (`.xa .xc .xf .xk .xv .xr`) | `level5.py xpck`; u16 offsets x4, names block Level-5 compressed | verified: all survey files open |
| Level-5 compression | u32 size<<3 \| method: 0 raw, 1 LZ10, 2/3 Huffman 4/8, 4 RLE | verified by textures that decode to clean images (methods 1, 2); 3 and 4 only by not failing |

## Identity build (phase 3, verified)

`python -X utf8 -m pytest -q -s tests/test_identity.py` builds in a temporary directory.
`python -X utf8 tools/build.py` keeps the result as `build/time_travelers_en.iso`. Both check
`rom.sha1` first and start from a fresh extraction, independent of the research files in `work/extract/`.

- `tools/disc.py` streams all 14 files back into their extents, rewrites the ISO9660 directory locations and
  sizes in both byte orders, and preserves the gaps. The 1,176,698,880-byte result compares byte for byte
  with the dump (SHA-1 `e8b6a6fdab73b50948c57818b127cb9b36b87caa`).
- `tools/cri.py` and `tools/build.py` repack all 38 CPKs from the inside out. The 23,040 TOC rows refer to
  10,641 distinct extents. Group rows by original offset within each archive. Even different names can
  share a block (C01's `mc05a_C01B_2100.xc` and `mc05a_C01B_2200.xc`). Check the files agree, write
  once, and recalculate FileOffset, FileSize and ExtractSize for every row. Align the ETOC to 2048 bytes.
  Both top-level CPKs end at the last payload byte with no ETOC.
- The rebuilt story archives feed the parent CPK. The build checks every rebuilt CPK for exact equality
  before retaining the original encrypted DNS wrapper. The encrypted executable also stays unchanged.
  This tests fixed-size packing only. A changed archive or executable still needs a separate build path.

## Which copy the game reads

- **Verified without an install** in PPSSPPHeadless. The identity image reaches the title menu on
  `tools/routes/boot.txt` (2,796 frames, `work/qa/smoke/final.png`). In a scratch copy, changing just
  the ISO directory name from `TT1MEM.DNS` to `TT1MEM.DNX` leaves the final frame black on the same
  route (`work/qa/identity-missing-dns/final.png`, smoke failure).
- **Guess** with an install present. The game may prefer the installed copy. Test that case before release.

## Growing files (free space)

The identity path rejects size changes. The phase 5 marker path in `tools/edited_disc.py` implements
the following separately and boots in PPSSPP. See [marker.md](marker.md) for its scope.

- ISO: `iso9660.patch` appends a file that no longer fits at the end of the image.
- CPK: the skill's generic `cpk.rebuild` writes a block per row and misses the alignment before the ETOC.
  Preserve the sharing above when expanding nested archives.
- PGD: size is in the encrypted descriptor and the block MAC table. The marker uses `pgd.py` for
  serialization. The keystream depends on position, so a file that moves
  inside the CPK re-encrypts differently and lands in the xdelta: keep unchanged files at their offsets and append
  replaced ones at the end (`platform-psp.md`).
- EBOOT: strings sit in NUL-terminated slots; a longer string needs relocation of its pointer (relocatable ELF).
  Re-sign with `pyeboot.sign`.

## Not yet checked

- An ELF scan for little-endian 32-bit values found no literal byte sizes or rounded sector counts for
  TT1MEM.DNS or TT1_PSP.CPK and no UMD CPK starting sector. The DNS sector (285712) occurs once at file
  offset `0x3038e8` among nearby increasing values. This does not rule out size, location or checksum checks.
