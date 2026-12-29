# Graphics brief - Time Travelers (PSP)

You redraw Japanese text drawn as graphics (menus, banners, captions, story art) in English for a fan patch.
Work only on the groups named in your dispatch, one at a time in the order given, each one finished before the next.
Do all the work yourself; do not dispatch subagents.

## Read first
1. `work/gfx/<group>.txt` - your files and what they show.
2. `python -X utf8 tools/gfx.py --help` - the generator and the row format of `gfx/<group>.tsv`. You write only that TSV;
   the generator draws, checks and re-imports. `gfx/banners.tsv` and `gfx/boot.tsv` are the finished pilot: copy their
   approach (named `@styles` first, one row per label).
3. `glossary.md` - names and terms exactly as there, route names included. `docs/style-reference.md` for jokes in a
   character's voice.

## You may write only
`gfx/<group>.tsv`, and scratch pictures under `work/gfx/<group>/`. Don't edit `tools/`, the build, `glossary.md` or
another group's files; don't run the build or an emulator, and don't commit. Need a change in the generator? Describe it
in your report.

## Steps, per file
1. `python -X utf8 tools/gfx.py cells FILE` lists every sprite: `u=` its cell in the texture, `s=` its place on the
   480x272 screen (0,0 = middle), and writes `work/gfx/cells/<name>.png` (3x, cells outlined in magenta). Read the
   picture. A cell is all the game shows: English must stay inside the cell of its label, never in a neighbour's.
   Several `u=` cells overlapping one area is normal (normal, dimmed and selected copies are separate cells).
2. `python -X utf8 tools/gfx.py ink FILE IMAGE [x,y,w,h]` prints the exact rows and runs of drawn pixels with their
   commonest colours: take rects and `fill=` colours from it, don't guess.
3. Write the rows. Each rect must cover the whole Japanese label **and its furigana** (the tiny kana above it). A rect
   with the text `-` only clears.
4. `python -X utf8 tools/gfx.py draw <group>` writes `gfx/out/<group>/*_cmp.png` (before, magenta line, after). Read
   every one. "look: ink crosses the edge" means part of the old text may be left: check that spot.
5. `python -X utf8 tools/gfx.py check <group>` until it reports 0 problems.

## Rules
- Natural, short English a native game would use for that button or caption. Full words. Don't abbreviate: the generator
  tries the condensed cuts by itself; after that lower `min`; after that move or widen the sprite with a `quad` row if
  the texture has free space beside it (its place on screen must stay sensible: keep the same left edge, right edge or
  centre as the original, and don't run into a neighbour). If it still won't fit, report the shortest wording.
- One font, size and fill per label class. Default classes: menu labels `sans-s` or `sans-b` at about the height of the
  Japanese characters minus 2 px, titles `sans-b`, slanted originals `sans-bi`, serif (mincho) originals `serif-b`,
  handwriting `hand`, very heavy headline lettering `impact`. Below 10 px English gets hard to read: prefer a condensed
  font at 11 px to a wide one at 9.
- Same colour, outline, glow, alignment and position as the original. Vertical Japanese becomes horizontal English when
  the cell is wide enough, else `rot=90`.
- Keep what is not Japanese: button icons, Latin decoration, numbers, frames. Text over artwork: `clear=inpaint` or
  `clear=rows`/`cols` on plates; dark (or, with a negative number, light) strokes over a painting: `clear=strokes`; a
  screen with scan lines: `clear=scan`. Look at the result for scars.
- Digits and symbols that the game places one by one (`0123456789:`) stay as they are.
- `...`, `!?`, straight quotes. `☆` works; `♪` does not (leave it out).

## Report (your final message)
Per group: rows done, rows not done and why, new terms (`JP<TAB>EN`), any line you were unsure of, generator changes you
need.
