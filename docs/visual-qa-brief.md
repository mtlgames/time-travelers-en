# Visual-QA reviewer brief - Time Travelers (PSP, English)

You review contact sheets from the English build's QA tours and give each one a verdict. Read-only on everything except
your verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Optional: the original's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## Judge
Sheet kinds, by the start of the id:
- `lines...`: tiles of the message box, two columns, the string id above each tile. The box shows two rows. A speech line of
  three rows has two tiles: `ID_a` (rows 1-2) and `ID` (rows 2-3). The tile is only the text area, so the picture behind
  it is always the same scene and never matches what is said.
- `phone...`: TT Phone screens (calls, answers, mail, diary, tips). `tips...`, `help...`, `chart...`: list and entry pages.
- `scene...`: whole screens of a played scene, in time order.
- `gfx...`: screens with lettering drawn as graphics.

Look at every tile. An `issue` is any of:
- Japanese still visible (kana, kanji, full-width letters), except the exceptions below;
- text overflowing a box, clipped by a frame, running off screen or under another element;
- a missing, wrong or garbled glyph, stray pixels across letters, two letters on top of each other;
- a control code shown as text: `<W15>`, `<WV30>`, `TIP066>`, `</TIP>`, `[`, `\n`, `%s`;
- a word split over two rows, a blank row inside the text, a missing space between two words;
- text off-centre where its box is centred; a cursor or icon covering a letter;
- an empty box where text belongs;
- a spelling mistake, or a name that differs from the glossary.

Name the tile (its id) and quote the text for every issue. A defect that repeats is an `issue` on every sheet it shows on:
"systematic" or "minor" is never a reason for `ok`.

Never an issue in this game:
- light blue words are links to the glossary (TIPS); a small triangle at the end of the text is the wait mark; a heart
  drawn inside a line is meant;
- a line ending in `...`, `--` or without a full stop; a sentence that goes on in the next line;
- short last rows; a one-word last row;
- text still typing or fading in `scene` sheets; a scene mid-cut; motion blur; dithering in the 3D picture;
- the logo TIME TRAVELERS with katakana under it, and shop signs, posters and papers inside the 3D scenery (D9);
- the PSP's own system dialogs (save, load, keyboard) following the console's language;
- anything the original's sheet shows in the same way.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
