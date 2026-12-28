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

## Phase 5

Verified on the marker build in PPSSPP. Keep the native proportional renderer. A record is four
little-endian u16s. The second is advance << 10 plus size index. The third is x << 4 plus page
number and the fourth is y << 2. Size records contain signed left/top and unsigned width/height.
The pages use 4-bit alpha indices into a 16-entry white palette. A 32-pixel by 8-row swizzle block
occupies four 32-byte tiles. Each 512-pixel row accounts for 16 table bytes on average.

`tools/latin.py` completes ASCII in the main character tables of all seven production fonts from
the two normal fonts plus hand-drawn punctuation. It retains the ruby records, extends the last
page on an eight-row boundary and checks new glyphs pixel by pixel. The engine interprets a bare
ASCII less-than as markup. Literal angle brackets use CP932 full-width codes pointing to the ASCII
glyphs. Keep ASCII delimiters on actual commands. The four samples in
`work/marker/tour/abc/03.png` through `06.png` cover space through tilde with extra spaces.
Use `sheet.py --crop 30,209,425,35 --zoom 3` to inspect them. Also see [marker.md](marker.md).
