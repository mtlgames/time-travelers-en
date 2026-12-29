# Text

**Shift-JIS (cp932)** throughout the script except seven UTF-8 system errors in EBOOT. Binary strings end in NUL.
Lua also has quoted literals and numeric byte lists. The fonts have Unicode glyph codes (`font.md`).
The conversion path and rendering limits still need in-game tests.

## Extraction and verification

Run `python -X utf8 tools/extract.py` after unpacking to write missing JSON banks only. Use `--out work/dump`
for a separate dump or `--lang vi` for a different target field. The default is `en`.
`python -X utf8 -m pytest -q -s tests/test_extract.py` checks the original ISO hash, unpacks into a fresh
temporary directory and verifies every original field against the checked-in banks. It also checks the
pool boundaries, pointer targets and file inventory. Results on disc 1.04 were 940 banks, 19,659 text
entries and 333 data rows. All 19,992 rows re-encode byte for byte without hex escapes.

Each bank has `source` and `copies` relative to the unpack root, plus `entries`. An event ID matches
`warp.py string EVENT:INDEX`, including three hash-only event names. Other IDs use the filename and a
hex address. Numeric `offset`, `size` and `ptr` are byte positions or lengths in the original unpacked
file, even inside a PCK. Size excludes quotes and NUL. For `form: char` it covers the ASCII arguments
inside `string.char(...)`. `jp` holds their decoded text. `literal` keeps Lua source escapes.
`nul` and `utf8` are C strings. Preserve real line breaks, spaces, ruby, waits and TIP resource directives
when generating markers. `max` is a provisional byte budget or null. `box` is a group for measurement.
Leave `status: data` unchanged. Do not use the JP value as a translation key.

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

Verified by `tools/text_pools.py` and the phase check. The 1,407 members of 35 event PCKs give 8,811
lines. Each PCK has one identical story copy. The other 510 configs have 447 TIPS titles, 447 bodies,
54 help lines, 137 tutorial lines, 62 recaps and 377 credits. Every pool byte belongs to a referenced
string, including three metadata fields (timestamp, author, machine). Ignore type-0 value -1.
There are 84 extra references to shared text across the script. Allocate a separate string and repoint
each use if translations differ. Copying over a shared target would change every use.

## Time travel chart and scenarios

- `mem/psp/script/tt1.flo` has 1,590 records of 512 bytes at 0x11440. Read the first C string
  (589 nonempty titles). The event identifier starts at +92. Tail bytes after an early NUL include
  old titles and editor memory. The 91-byte budget is an upper bound from the next field.
- The nine `tt1*.scn` files have different initial flags but agree from 0x15B onward. Patch the
  shared text in each and preserve each header. At 0x26C7 the 1,453 variable-length nodes start.
  Each has a u16 index, u32 type, type-specific fields, then branches with nested lists. Their names
  occupy 36-byte records at 0x16BB9. Header words at 0x30, 0x34 and 0x38 locate the three text pools.
- A type 1 node has an option count byte at +9 and one u32 at +14 relative to 0x2380D. The options
  follow each other through their NULs. The timeout path has no caption. All 77 groups walk to exactly
  201 options. Type 4 has u32 offsets at +10 and +14 relative to 0x25368 (74 ending titles) and
  0x25FB0 (74 hints). The last string ends at EOF. Recalculate both header and node offsets on growth.

## TT Phone

All text pointers under `sep/TTP/psp/ttp` are u32 file offsets. The count and directory offset are at +8
and +12. The readers reconcile the pointer sets with every NUL-delimited string.

- The 304 `call/*.bin` files have 8-byte segment descriptors (id, u16 count, offset), then 16-byte
  commands (two counts and two offsets) for 16-byte subtitle and response records. Their first word
  points to text or is zero for no line. There are 4,207 subtitles and 1,924 responses. The file ends
  with zero padding to 16 bytes.
- `table/*.bin` uses 32-byte records except `event.bin`, a calendar of 365 × 96 byte IDs.
  Diary and mail store title and page-list offsets at +4 and +8. Tips uses +12 and +16.
  Page lists hold u32 pointers. Mail also has reply lists at +12 with 8-byte entries.
  Counts are 149 diary titles and 355 pages, 177 mail subjects, 251 pages and 392 replies,
  60 tip titles and 152 pages. Keep the dollar separator in phone tip titles.
- The last scene (class `CzanAR` in `zan_flows.lua`: voices `sp_m03_*`, one after another by frame number) has no text.
  `patches.farewell` adds text objects and `script/farewell.tsv` has the lines. The game's own dark edge
  (`Msg_GradationSet`) hangs this scene at the third line, so black copies stand behind the letters.
- The date calls (`sp_d*`, type SpD in `zan_flowb.lua`) hold staff notes in between the lines ("Makoto strikes a pose"):
  every text there without a voice clip is one. The program types any text, so `patches.directions` draws them as spaces
  of the same length (same timing, nothing to read). Shown by the code and the data, not on screen: the phone's debug menu
  does not connect a date call. The other call types have no such notes. Voice groups with no text file: `sp_m02` reads the mails of `sp_d0x.stb` (redrawn pictures);
  `sp_a20`, `sp_a21`, `sp_x02` are played by nothing on the disc.

## Lua, QTE and executable

- `tools/text_literals.py` lexes the CP932 Lua sources before mapping back to byte offsets. This
  avoids interpreting a trailing 0x5C byte as an escape. There are 429 Japanese numeric byte lists
  and 528 quoted literals including data. The 42 `.qte` files include 20 playable quiz choices in
  R03 and 108 result labels used as data. Four Lua banks with text have identical copies in TTP.
  Keep motion IDs, digit conversion tables, delimiters and debug strings intact. Load and save menus
  compare stored titles against fullwidth ENDLESS strings. Check compatibility with old and translated
  saves before changing either side of those comparisons.
- The ELF map covers 95 positions, including diagnostics and formatting data. Seven utility errors
  starting at 0x2C2A38 through 0x2C2BBC use UTF-8. The chapter label at 0x2CB8D0 and chart message
  at 0x2CC978 immediately follow nonzero bytes. The map uses file offsets, with original length
  as the conservative maximum pending relocation work.
- A separate kana and name sweep of unpacked files and XPCK members found QTE options, plus editor
  identifiers in `.stb`, material labels and noise in textures or motion data. No script found in
  the lipsync packs. Graphics, movie subtitles, hidden code-built text and runtime visibility are
  outside this byte check. See `graphics.md` and use the marker tour to look for missed text.

## Text Log (Up during a scene)

- An entry keeps the row breaks of the message box. Three copies of the same code turn them into log text (`0x089148A8`
  counts, `0x0891D53C` adds a line, `0x08926A98` fills the list): spoken lines (with 「) go through the join `0x08914C54`,
  which dropped the break without a space; narration (＊＊) did not go through it at all.
- `0x089A82FC` places the characters of every text object. It breaks a row that is too long only at a two-byte character.
  Object `+0x9E8` is the width, `+0x9EA` the height; the log is the only object of 346 x 272.
- `tools/logwrap.py` and two of the words lists in `tools/patches.py` change this: the join writes a space, narration is
  joined as well, and at each space the log checks whether the next word still fits. Row counts come from the same pass,
  so scrolling follows. Seen on `R02A_0000`, `S02A_0010`, `P02A_0000`, `H02A_0010`.
- On a black picture the log of `H02A_0000` shows an empty bar: the original disc does the same.

## Open

- Actual RAM limits on expanded chart titles, packed text and type-specific pointers.
- Which voiced scenes draw their subtitles from the event text and when (`.stb` timing).
