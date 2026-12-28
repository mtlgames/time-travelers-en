# Text drawn as graphics

Textures are `IMGP` (`.xi`), usually inside XPCK. Decoder: `tools/level5.py` (8x8 tiles through a tile table, then PSP
swizzle of 16x8 blocks; palette 16- or 32-bit, or raw 32-bit). Verified: decoded sheets are clean images. No encoder
yet (phase 6).

```
python -X utf8 tools/level5.py png work/gfx_survey/ui work/extract/mem/psp/menu ... # unique PNGs + index.tsv
python -X utf8 tools/texsheet.py work/gfx_survey/ui/index.tsv work/gfx_survey/sheets/menu "mem/psp/menu"
```

Paths below are under `work/extract/`; `sep/*` = the per-story CPKs. The same texture is often stored in several
archives: the build must write every copy listed in `index.tsv`.

## To translate

| Group | Files | Text |
|---|---|---|
| Boot cards | `umd/psp/menu/caution.xa`, `autosave_caution.xa`; `mem/psp/menu/fiction.xa`, `a_story_with_you.xa` | piracy warning, autosave notice, fiction disclaimer, maker card |
| Title | `mem/psp/menu/title_new.xa:001` | はじめから / つづきから / データインストール buttons |
| Mode and character select | `chara_sellect.xa`, `modeselect.xa`, `mainmenu_*_big.xa` (7, one per character) | instructions, MAIN MENU items, character-part names |
| System menus | `optionmenu`, `saveloadmenu`, `tiplistmenu`, `tipview`, `helplistmenu`, `helpview`, `timestoplistmenu`, `timetravel_chart`, `timetravel_chart_tex.xi`, `avantlist`, `tutorial` | headings, buttons, chapter names, TIPS categories |
| In-game overlays | `navi.xa`, `icon.xa`, `text_outline_chara.xa`, `qte_telop01-18.xa` (17 command banners), `qte_skip.xa`, `qte_rhythm.xa`, `goodchoice_untimelock.xa`, `control_a/b/c.xa` (controls screens) | button help, hints, auto/skip play messages, QTE commands |
| Name captions | `sep/*/psp/telop/{mc,sb}NNa_telop*.xa` (24) | job + character name |
| Date and place captions | `telop/m07a_5000_c1, 5010_c1, 6000_c1/c2`, `c01a_0010_c7` (safety note), `c03a_3240_c11`, `h02b_3180` (☆笑い待ち☆), `s04b_0100_c9-c15` (四字熟語 x4), `r03a_0210_c3` | |
| Red flashing text | `telop/i02a_0000_c3, 0010_c2, 0020_c4, 0030_c3, 0040_c2`, `c03a_3000_c5`, `h03a_0110_c6` | オマエハ何ヲ失ッタ？, 仕事, 時間, 自由, 希望, 未来 |
| Net comment walls | `telop/c05a_*` (9 textures), `telop/r05a_3010_c*` (8) | vertical viewer comments mixed with ASCII art |
| Story art with text | `telop/C01A_1122_c2/c5`, `h03a_1120_c5` (university site), `m07a_6000_c5-c15` (photo collage), `r03a_2510`, `r03b_0400_c8` | newspaper, sale banner, web page, award captions |
| Effect screens | `ef_M07A_5000_c00300.xc` (稼働試験中, 全システム正常), `ef_A01A_0030_c05100.xc` (緊急退避通告) | in-world monitors |
| TIPS pictures | `mem/psp/tip/tip0310, 0410, 0640, 0650, 1010, 1190, 1240, 1310, 1760, 2060, 2930, 3000 (.xa/.xc)` | diagram labels, magazine pages, goods lettering |
| TT Phone UI | `sep/TTP/psp/ttp/menu/*.xa` (birthday, call, couthion, cstm, diary, dress, mail, navi, select, skip) | labels, buttons, descriptions |
| TT Phone screens | `ttp/call/sp_d0x/mail01-09a.xa` (farewell mail, 11), `sp_m0x/op_window*.xc`, `telephone.xa`, `telop01/02.xa` | dialogs, web page, letter text |

## Video (`umd` CPK `psp/mov/*.pmf`, H.264 + ATRAC3+)

| Movie | Burned-in Japanese |
|---|---|
| `avant_title.pmf` (8 min prologue) | opening caption, dialogue subtitles with ruby, vertical narration cards. `M07A_5070.pmf` repeats part of the scene without subtitles or credits: a possible clean source |
| `A01A_0000_0010.pmf`, `A01A_0040.pmf` | vertical narration cards, `－18年後－` |
| `TTP_Opening.pmf` | narration subtitles |
| `yokoku_chapter02-07.pmf` | next-chapter preview lettering |
| `tip0410, tip0640, tip2930.pmf` | diagram labels |

The other 75 movies show no Japanese in the two frames sampled from each (checked at 45% and 85%): `continue`,
`endless`, `happyendless`, `timelock`, `timetravel` cards are already English. A full-length sample of the BadEnd
movies was not taken.

## Kept as is

- Logo (`TIME TRAVELERS` with katakana under it: title, icons, PIC1, `charatitle_*`, `mode_timetravelers.xc`): it is
  the official logo (D5).
- Scenery on 3D models and maps (`ttp/bg/*` signs and posters, `tip/*.xc` model skins): world art. Model and map
  textures under `sep/*/psp/{model,map}` were **not** surveyed; in phase 8, redraw any that a close-up makes readable
  story text.
- English-only art (opening credits, LOCK/UNLOCK, COUNT DOWN, THE END, fault screens).

## Not yet covered

The marker tour (phase 5) is the second half of the survey: anything still Japanese on screen then gets a row here.
