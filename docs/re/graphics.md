# Text drawn as graphics

Textures are `IMGP` (`.xi`), usually inside XPCK. `tools/level5.py` decodes and encodes them (8x8 tiles through a tile
table, then PSP swizzle of 16x8 blocks; palette 16- or 32-bit, or raw 32-bit) and moves the quads of a sprite archive.
Paths below are under `work/extract/`; `sep/*` = the per-story CPKs. The same texture is often stored in several
archives: `gfx.edits()` writes every copy.

```
python -X utf8 tools/gfx.py cells FILE        # sprites of an archive: quad, texture cell, screen place
python -X utf8 tools/gfx.py draw GROUP...     # gfx/out/<group>/*.png and before/after sheets
python -X utf8 tools/gfx.py check             # all groups, about 40 s
python -X utf8 tools/gfx_disc.py [GROUP...]   # original disc with only the redrawn graphics
python -X utf8 tools/movie.py check           # burned-in text of the movies (cached; a new avant_title takes 5 minutes)
```

The redraws are data: `gfx/<group>.tsv` (rules in `docs/graphics-brief.md` and `gfx.py --help`). `flashes`, `storyart`
and `tipart` are written by `tools/gfxgen/<group>.py` (slanted lettering, fills over opaque art): edit the script and
run it again. The build takes `gfx.edits()` and `movie.edits()`: both return {path: new bytes}.

## Survey, all redrawn (phase 6)

| Group | Files | Text |
|---|---|---|
| boot | `umd/psp/menu/caution.xa`, `autosave_caution.xa`; `mem/psp/menu/fiction.xa`, `a_story_with_you.xa`, `title_new.xa` | piracy warning, autosave notice, fiction disclaimer, maker card, title buttons |
| mainmenus | `chara_sellect.xa`, `modeselect.xa`, `mainmenu_*_big.xa` (6, one per character) | instructions, MAIN MENU items, character-part names |
| sysmenus, listmenus | `optionmenu`, `saveloadmenu`, `tiplistmenu`, `tipview`, `helplistmenu`, `helpview`, `timestoplistmenu`, `timetravel_chart`, `timetravel_chart_tex.xi`, `avantlist`, `tutorial` | headings, buttons, chapter names, TIPS categories |
| banners, overlays | `navi.xa`, `text_outline_chara.xa`, `qte_telop01-18.xa` (17 command banners), `qte_skip.xa`, `qte_rhythm.xa`, `goodchoice_untimelock.xa`, `control_a/b/c.xa` | button help, hints, auto/skip play messages, QTE commands |
| captions | `sep/*/psp/telop/{mc,sb}NNa_telop*.xa` (24), `m07a_5000_c1, 5010_c1, 6000_c1/c2`, `c01a_0010_c7`, `c03a_3240_c11`, `h02b_3180`, `s04b_0100_c9-c15`, `r03a_0210_c3` | job + character name, date and place, safety note, 四字熟語 |
| flashes | `i02a_0000_c3, 0010_c2, 0020_c4, 0030_c3, 0040_c2`, `c03a_3000_c5`, `h03a_0110_c6` | オマエハ何ヲ失ッタ？, 仕事, 時間, 自由, 希望, 未来 |
| comments | `c05a_*` (7), `r05a_3010_c*` (4), and the effect screens `ef_M07A_5000_c00300.xc`, `ef_A01A_0030_c05100.xc` (overlays) | vertical viewer comments with ASCII art, in-world monitors |
| storyart | `C01A_1122_c2/c5`, `h03a_1120_c5`, `m07a_6000_c5-c15`, `r03a_2510`, `r03b_0400_c8` | newspaper, sale banner, web page, photo collage, award captions |
| tipart | `mem/psp/tip/tip0310, 0410, 0640, 0650, 1010, 1190, 1240, 1310, 1760, 1990, 2060, 2930, 3000` | diagram labels, magazine pages, goods lettering, a snack wrapper |
| phoneui | `sep/TTP/psp/ttp/menu/*.xa` | labels, buttons, descriptions |
| phonescreens | `ttp/call/sp_d0x/mail01-09a.xa` (11), `sp_m0x/op_window*.xc`, `telephone.xa`, `telop01/02.xa` | farewell mail, dialogs, web page, letter text |
| flashbacks (phase 8) | `sep/*/psp/flashback`: `h05a_2030_c2`, `S02A_0000_c4`, `R03A_2310_c4`, `r06a_1030_c1/c2`, `R02A_1210_c1` (two pictures each, shown in turns); `telop/c04a_0000_c2` | the riddle, a child's sketchbook, a school book, writing on a photo, boxes of pens; the ticker of the terror alert (its rows run through as one: three in C04A_0000a, four in C04A_0230a from the copy `c04a_0230_c26` with other cells) |
| chartpics (phase 8) | `mem/psp/menu/timechart/thumb_l`: `P01A_2130`, `R02A_1210`, `C02B_BadEnd_015`, `C05A_0040` | the stills of the Time Travel Chart whose text can be read |

The first survey missed two whole folders, `flashback` (324 textures) and `menu/timechart` (412). Phase 8 therefore listed
every texture folder of the disc and had each one read by a second reader, 12 to 36 pictures a sheet; at 50 a sheet small
writing was missed. The rest of those folders holds only the emblem る, gravestones, papers and signs nobody can read.

Two rows may not draw copies of one texture differently: the later one silently overwrote the English date card until
`gfx.py check` learned to fail on it. A copy in another archive may also cut other cells out of the same picture:
`tools/debug/cutcells.py` lists those whose edges run through letters (what it lists today is cut like that in the
original too, or is a portrait of the main menu). The black banners with an orange edge (QTE commands) and the vertical viewer
comments look as in the original.

No Japanese in `icon.xa`, `c05a_3000_c5`, `c05a_3010_c1` and `h03a_1120_c5_2`, which the first survey listed.

## Video (`umd` CPK `psp/mov/*.pmf`, H.264 + ATRAC3+)

`tools/pmf.py` reads and writes the container and re-encodes only the groups of pictures that change; `tools/movie.py`
removes the Japanese and draws the English of `gfx/movies.tsv`; `tools/tilt.py` does the preview cards of
`gfx/previews.tsv` (camera moves in `gfx/tilt.json`). Subtitle rows `=A01A_...` take their words from `script/`, so
a script fix re-renders the movie. All were looked at frame by frame in sheets.

| Movie | English |
|---|---|
| `avant_title.pmf` (8 min prologue) | opening card, 120 subtitles, closing cards, "18 Years Later". `M07A_5070.pmf` repeats part of the scene without subtitles |
| `A01A_0000_0010.pmf`, `A01A_0040.pmf` | narration cards, "18 Years Later" |
| `TTP_Opening.pmf` | narration subtitles |
| `yokoku_chapter02-07.pmf` | next-chapter preview lettering (75 slanted cards in 02-06, 6 lines in 07) |
| `tip0410, tip0640, tip2930.pmf` | diagram labels |

`tools/burned.py` finds the burned-in subtitles of the prologue letter by letter: they are typed, and a second row pushes
the first up over about four frames, so a clean picture has to be taken per letter and per frame. `movie.py lines MOVIE`
lists what it found, and `movie.py check` fails when a Japanese line has no cue (that is how "くっ!" turned up).

The other movies hold no Japanese: phase 8 went through all 87 in full-length sheets. `continue`, `endless`,
`happyendless`, `timelock`, `timetravel` cards are already English. `M07A_5070` gets the game's own subtitles.

## Kept as is

- Logo (`TIME TRAVELERS` with katakana under it: title, icons, PIC1, `charatitle_*`, `mode_timetravelers.xc`): it is
  the official logo (D5).
- Scenery on 3D models and maps (`ttp/bg/*` signs and posters, `tip/*.xc` model skins): world art. Phase 8 surveyed the
  model and map textures under `sep/*/psp/{model,map}` (`tools/debug/props.py` lists them per event, 82 sheets): what a
  close-up makes readable is redrawn in `gfx/props.tsv` (boards, slips, two banners, a letter, a watch, a caller's name, the
  newsroom sign; the last is a 32-bit texture without a palette, `level5.encode` writes both kinds).
  The rest stays: street, shop and parking signs, the school's wall sign, blurred or unreadable small print, the crayon
  box, the front of the résumé (only its blank back is filmed), the "る" emblem on Ressenti☆Man's helmet and belt.
- Clothes of people (`props.py --people`, 315 textures): Koimura's shirt (非実在美少女LOVE, read out by the narration
  while the camera closes in on it), Hayami's and Napa's badges and the plate on the loader are redrawn in
  `gfx/props.tsv`. The 肉 drawn on a forehead stays: it is a joke about that character, and TIP 205 explains it. The
  small copies for far away (`*_l_mdl`) keep the original letters, which are blurs there.
- The red warning monitors inside `avant_title`: the picture already says SITUATION: OUT OF CONTROL.
- Illegible fine print: newspaper and magazine columns, back covers (tip0310, tip1310, tip2060), blurred riddle backgrounds.
- English-only art (opening credits, LOCK/UNLOCK, COUNT DOWN, THE END, fault screens).

## Seen in the built game (phase 8)

`tools/debug/arttour.py` films every event that loads a redrawn picture, one shot a second; `tools/debug/unseen.py` lists
the pictures no shot caught, and those were looked for by hand. The status text over the visitors in M07A_5000 is mirrored
in the original too (seen through the glass). Everything the phase-7 list
wanted looked at is fine on screen: painted-out patches, magazine covers, the web page, captions longer than their rule,
idiom cards (s04b_0100, a quarter second each: filmed frame by frame), main menu lines, help pages, TIPS folders.

- `ef_A01A_0030_*` are overlays of a real-time version of the prologue; the game plays `avant_title.pmf` instead, and a
  warp there stops on a black title card. They are redrawn but were never seen on screen.
- Character select and chart: the Japanese name is cleared and the Latin name stays where it was, so the upper half of the
  plate is empty.
