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
- Sheets in a folder of their own (`outline/`, `choice/`, `help/`, ...): a string viewer puts each text of the game into one
  sample screen of its kind. So the header, the picture, the entry number and the speaker around it never change and need
  not match the text ("Detective 14:00" above every recap, "Crossing No. 001" beside every category); lists and choices
  pair texts that never meet in the game; `28` stands for a number the game fills in. Judge the lettering and how the
  text sits in its box. A tile without any text is an issue.
- `scene...`, and ids that start with an event name (`C01A_0020_000`): whole screens of a played scene, one a second, in
  time order. These scenes hold lettering that was redrawn in English: TV captions and banners, job titles, magazine
  pages, phone and computer screens, signs, slogans. Read each piece of it on the frame where it shows best.
- `log_...`: the Text Log over a scene: orange rows beside a scroll bar, an orange bar on the chosen row, chapter titles
  in 【】, spoken lines in 「」. A long line goes on in the next row; a new entry starts a new row.
- `tips...`: entries of the encyclopedia; `TIP..._zoom` is the picture of the entry before it, enlarged.
- Other names (`title`, `options`, `menu_...`, `phone_...`, `new_game`): one menu screen or film, step by step.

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
- the kana emblem on the hero's helmet and belt, 肉 drawn on a forehead, unreadable small print, clothes seen from so far
  that their lettering is a blur (a close-up of Koimura's shirt reads "Nonexistent Beauties LOVE" sideways, badges "Mamoru
  Hayami" and "Napa");
- viewer comments that run down the screen letter by letter; black command banners with an orange edge;
- the French word SOLDES on the sale leaflet;
- the PSP's own system dialogs (save, load, keyboard) following the console's language;
- anything the original's sheet shows in the same way.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
