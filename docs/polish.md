# Polish list

Small things to settle before phase 8. Tick a line when it is done or ruled.

## Text shortened to fit (D4: engine work first, then these can grow)

- [x] TIPS list titles (`tip_title`, one row of 232 px, no scrolling): ruled (D18), they stay shortened for this release.
  About 35 titles are shorter than the words that link to them. If the list ever scales or scrolls a row, they can grow:
  rows in `Tip_List_ja.cfg.bin` 000bcc 000cf8 000d0c 000d48 000dac 000f3c 000fa0 00107c 001090 001194 0011d0 001220 00134c
  001374 0013ec 0014f0 001568 001608 00161c 00166c 001770 00184c 00193c 0019b4 001c34 001cc0 001cfc 001fe0 0020bc 002120
  002134 00215c 002184, and 0003c0 000424 0004b0 000528 000578 000690 0007e4 000974 0009ec 000a8c 000ab4 002080.
- [x] Staff roll rows with initials: full names now; the build scales the long rows (D16).
- [x] Narration box shows 2 rows a page: ruled (D18), a third row needs engine work. The trimmed lines keep their meaning and
  passed review: C01A_1122:3 C01A_1121:0 C01A_1130:11 C02A_1210:1 S02A_1010:7 P01A_0005:1 P01A_0005:6 P01A_1008:1
  P01A_1008:15 P01A_1240:3 P02A_0120:0 P02A_0120:1 P02A_0120:4 P02B_2110:9 P02B_2200:6 R02B_2100:1 R02B_2120:1 R03B_0150:4
  R03B_0180:2 C03A_3240:3 C03A_3240:4 C03B_1200:2 S05A_0230:4 P03A_1000:4 R05A_3010i:0.
- [x] Other trimmed lines: ruled (D18), same reason (fixed boxes): H04A_3110:17 H04A_3120:23 H04A_3120:24 H04A_3120:27
  H06A_3000:8 S06A_2100b:17 sp_b07:000140 sp_b04:000460 sp_b11:0002b0 sp_t13:0002c0 sp_t02:000330 sp_t05:000390
  sp_t07:0002e0 sp_t08:000170 sp_t10:000110 sp_a10:000140 tt1.flo:02e040.
- [x] Names read by guess (C03A_3240 victims, staff-roll names without ruby): ruled, no official credit has turned up.

## To look at in the game

- [x] ① as a heart: the English lines now use ① itself, the game's own glyph, as the Japanese does (S03A_3100:1, S03Q_3080:1).
- [x] Calls that name Makoto on purpose (sp_d39 d42 d45 d47 d49): ruled, the Japanese does the same, so the game's own
  call order decides when they play; the translation changes nothing there.
- [x] I06A_0010b:0: ruled, the wording matches the Japanese line and its two TIPS links.
- [x] TT Phone web page art (`op_window*`): readable in the redrawn sheets (`gfx/out/phonescreens`).
