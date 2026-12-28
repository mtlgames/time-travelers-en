# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| Normal, telop, staff roll and phone FNTP01 fonts | Player's Time Travelers PSP 1.04 disc | Original game assets | Read locally only, audit the release delta | Marker | Preserve original glyphs, borrow missing Latin from normal faces |
| `fonts/FiraSans*.ttf` (14 cuts: normal, Condensed, ExtraCondensed) | Fira Sans 4.203, Mozilla Foundation and Telefonica, Google Fonts | SIL OFL 1.1 (`fonts/OFL-FiraSans.txt`) | Yes, as rendered pixels | Text drawn as graphics, movie subtitles | None, only rendered |
| `fonts/Anton-Regular.ttf` | Anton 2.116, github.com/googlefonts/AntonFont | SIL OFL 1.1 (`fonts/OFL-Anton.txt`) | Yes, as rendered pixels | Banners, red flashing text | None, only rendered |
| `fonts/PatrickHand-Regular.ttf` | Patrick Hand 1.003, Patrick Wagesreiter, Google Fonts | SIL OFL 1.1 (`fonts/OFL-PatrickHand.txt`) | Yes, as rendered pixels | Handwriting on phone screens and art | None, only rendered |
| `fonts/PTSerif-*.ttf` (2 cuts) | PT Serif 1.000W, ParaType, Google Fonts | SIL OFL 1.1 (`fonts/OFL-PTSerif.txt`) | Yes, as rendered pixels | Serif labels, chapter previews, story cards | None, only rendered |
| Punctuation | Fira Sans Medium (row above) for `$ @ ^ + { } ~`, the bar and the backtick; `&` from the game's staff-roll font; `'` and `;` put together from the font's own `,` `:` | SIL Open Font License 1.1 | Yes | Missing ASCII | Drawn by tools/latin.py at the size of the font's letters |
