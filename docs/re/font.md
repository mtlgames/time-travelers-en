# Fonts

`.xf` = XPCK with `FNT.bin` (`FNTP01`) and glyph pages (`.xi`, several 1-bit glyph layers packed into the colour
channels). Fonts: `psp/fnt/nrm_main.xf`, `nrm_sub.xf`, `dbg.xf` (UMD CPK); `telop_main.xf`, `telop_player.xf`,
`telop_sp.xf`, `staffroll.xf`, `ttp_main.xf` (data CPK).

`FNT.bin`: at 0x1C three pairs (offset/4, count): glyph sizes, main glyphs, small (ruby) glyphs; each table is Level-5
compressed. Glyph records are 8 bytes, first u16 = **Unicode** code point, sorted. Verified: all seven non-debug fonts'
code lists are sorted and read as real characters.

The fonts are subsets of the characters the Japanese script uses. ASCII coverage in `nrm_main`: 78 of 95 (missing
e.g. `! $ % & ' ( ) * +`); `telop_main`: 4. English needs full printable ASCII added to each font that shows English,
with proportional advance widths. Guess: the per-glyph size table already makes drawing proportional.

Record fields beyond the code point, and the glyph page packing: not decoded yet (phase 5).
