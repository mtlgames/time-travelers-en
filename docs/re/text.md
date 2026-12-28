# Text

Encoding: **Shift-JIS (cp932)**, NUL-terminated, in every source below. Verified: the strings decode to readable
dialogue, and the EBOOT and texture Japanese match the boot screens. Not yet proven on a drawn line (marker build,
phase 5). Font glyph codes are Unicode (`font.md`), so the engine converts at run time (guess).

## Markup (seen in the strings)

| Markup | Meaning | State |
|---|---|---|
| `[漢字/かんじ]` | ruby: base / reading. English drops it | guess from content |
| `\n` (two characters, backslash and n) | line break in cfg.bin strings | guess |
| `<W15>` `<WV3>` | wait (number = length) | guess |
| `<B>` | unknown (991 uses in events) | unknown |
| `<TIP12>...</TIP>` | highlighted TIPS link; the number is the tip id | guess |
| `[甲斐/かい]「...」` | the speaker name is part of the string | verified by reading |
| `<WN]>`, `<wvN>` | one-off typos in the original | verified by reading |

## cfg.bin (`tools/cfgbin.py`)

Header `u32 entries, strings_offset, strings_length, string_count`; entries `u32 key hash, u8 n, 2 type bits per value,
pad to 4, n x i32` (0 string offset, 1 int, 2 float; -1 = no string); then the string table. Pointers are offsets into
the string table, so strings can grow. Verified (`tools/recon_check.py`): all 1407 event `.pck` members and all help/tip/tutorial/outline/staffroll
files parse and decode. Text entries use key hash `58ece6d7` (values: int, int, string). An event `.pck` member is
`u16 100, u16 n, n x u32, cfg.bin`. `.pck`: `u32 count, count x (hash, offset, size)`, members 0xFF-padded.

## Sources and size (unique Japanese strings; characters include ruby markup)

| Where | What | Strings | Chars |
|---|---|---|---|
| `mem/psp/txt/event/pck/*.pck` (35; byte-identical copies in `sep/*/`) | story dialogue and narration | 8,283 | 370k |
| `mem/psp/txt/tip/*.bin` (448) | TIPS encyclopedia | 870 | 96k |
| `mem/psp/txt/outline/*.bin` | story recaps | 46 | 12k |
| `mem/psp/txt/tutorial/*.bin`, `help/*.bin` | tutorials, help | 191 | 17k |
| `mem/psp/txt/staffroll/*.bin` | credits | 353 | 3k |
| `mem/psp/script/tt1.flo` | time travel chart: node titles and conditions, in **fixed-size buffers** | ~530 | 8k |
| `mem/psp/script/tt1*.scn` | choices and scene names (fixed slots likely) | ~230 | 5k |
| `sep/TTP/psp/ttp/call/*.bin` (`TTP_CAL`) | TT Phone call subtitles | ~2,900 | 104k |
| `sep/TTP/psp/ttp/table/{mail,diary,tips}.bin` (`TTP_MAIL` etc.) | TT Phone mail, diary, tips | ~1,370 | 81k |
| `psp/script/lua/**` (mem and `sep/TTP`) | system prompts (`ゲームを続けます`), `zan_define.lua` UI words; most Japanese is comments and debug `Print` | few hundred | |
| `EBOOT.ELF` | save/load and error dialogs, chapter names, TIPS categories, SD card messages | ~80 | |

Not text: `psp/script/event/**/*.stb` Japanese strings are editor names (`ITM_`, `CHR_`, `MAP_`, `2DO_`);
`lipsync/*.p3lip.pck` are mouth timing (guess: no Japanese strings in them).

## Open

- `tt1.flo` / `tt1.scn` record layout and slot sizes (phase 4).
- TTP binary layouts: offset tables vs fixed slots (phase 4).
- Which voiced scenes draw their subtitles from the event text and when (`.stb` timing).
