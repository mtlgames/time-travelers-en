# Marker disc and in-game widths

Run from the repository root after `python -X utf8 tools/unpack.py` on the original disc. Keep the
unpack directory pristine. The edited build uses it as input and verifies the original disc hash first.

- `python -X utf8 tools/marker.py export` walks the banks, encodes and rereads pointer tables,
  checks marker widths and writes `work/marker/index.tsv` (short tag, script id, group, raw text),
  `text.tsv` (id, group, displayed JP, displayed marker) and `widths.tsv` (normal Latin advances).
- `python -X utf8 tools/marker.py build` also writes `build/time_travelers_marker.iso`.
- `python -X utf8 tools/marker.py check` also smoke tests it, records the routes in
  `tools/debug/measure.py` and runs the skill's `boxes.py` on `docs/boxes.tsv`. Proof PNGs and states
  stay in `work/marker/tour/`. Reuse requires the same ISO, route code, scene list and proof hashes.
  The first tour may take several minutes when all emulator slots are occupied.
- To repeat a route, for example, run
  `python -X utf8 tools/debug/measure.py example P02A_0000 "@tips_entry"`.
  The last frame and RAM dump are in `work/marker/tour/example/`. Keep old states away from a new disc.

## Scope

Phase 4 counted 19,992 rows, including 333 marked data. Phase 5 writes 19,370 distinct IDs to 925
files including copies. In the next phase filter out `not marker.group(e) or marker.unused(e)`.
Keep the original rows and their references in the rebuilt files, including the following 289 more exclusions.

- The diary list uses the two date formats in `zan_flows.lua` in both retail and debug mode.
  The list shot shows CE4 with generated digits. None of the 149 stored diary titles drew.
  Many have a placeholder month zero. Translate the formats and actual pages.
- Keep 136 menu data entries intact. These are numeric clock parts, dashes, the full-width dot plus
  format specifier preceding help titles, and four ENDLESS save keys. The save and load menus compare
  the latter as data and separately display colour-marked versions. Translate the display copies.
- Preserve two empty event cues and two editor scene labels. Recheck the latter if ever logged in play.

The marker disc has QA-only Lua changes. It enables TT Phone subtitles and debug lists, routes History
to the original phone credits, opens the locked phone icons and fills the Time Stop list. The normal story
choice in P01 reaches ending 1. Square opens the hint. Warping directly to P01B_BadEnd_001 caused
an invalid read. Use the recorded branch. Choose Circle without pressing down at the beginner's guide
prompt to enable tutorials. A leading + on a measurement event does that. A leading ! forces the special
chapter card, which draws the character string. The chart warning probe selects the game's warning
state without a selected node. The system probe displays the empty-log message in that notice window.
These debug changes are confined to the marker build and PPSSPP RAM. Exclude them from a translation.

When the last line before a Time Stop gets shorter, a fixed number of Circle presses can skip the
ending entirely. The tour waits for the yellow Hint button before saving the state for Square. On a
miss, replay from `work/marker/tour/bad2/06.ppst` with `measure.py`, advancing one press at a time.

## Rendering

Coordinates and conservative budgets are in `docs/boxes.tsv`. Normal messages advance by the FNTP01
width plus one pixel. For instance the 48-character narration test advanced about 402 pixels (354 plus
48). That left too little room for the triangle. The marker adds trailing spaces and the dialogue limit
reserves space. Use stored word breaks in English, retain waits, highlights and icons, and account
for the last line separately. A single line with a speaker is displayed at x=76 and narration at x=32.
The engine hides the name and opening bracket in the spoken line. Keep the speaker cue for the log.
The first 3 rows beside a landscape TIP image need a left inset. A 46-space marker starts at x=246.
Without it the image hid the text. Keep the resource directive, including the trailing colon.
The Time Stop list splits the chart title on a full-width space. Preserve it even with an English number.
The caption on the ending itself comes from the scenario pool.

In the marker export, 2,044 rows at least doubled their source text byte count (line endings
normalized). The widest markers in the spoken, narration and phone subtitle groups reach 320,
384 and 248 px respectively. Other fields can have spare room, especially fixed executable slots.
Do not treat a measured layout as proof of the size of an engine buffer. The punctuation and
tile-page tests are in `tools/latin.py` and `tests/test_marker.py`. Keep the four torture frames
when comparing a new font.

`tools/widths.py` models the marker strings. It expands date/year examples, counts BLANK widths,
removes controls and ruby readings and measures the body of spoken lines. The English lint will need
the actual maximum for each variable, per-line icon placement, every scrolling page and the glossary
speaker expansion. The proof covers representative windows, not every row, every phone message,
all system failures or all flowchart branches. Check layout again with the English text. Texture labels
and film subtitles remain in the graphics survey. An existing data install and real PSP hardware remain
untested.

## Storage

`tools/insert.py` rebuilds cfg pools, splitting shared references where needed. The PCK sizes include
each prefix and 16-byte padded cfg. Scenario group pointers address consecutive strings. Phone tables
are absolute and calls align to 16 bytes. Direct EBOOT writes are limited to original slots. The tool
preserves bytes beyond each replacement NUL. Lua quoted literals will require escaping before inserting
free-form translations. The marker alphabet avoids quotes in Lua.

`tools/edited_disc.py` preserves CPK sharing, leaves unrelated blocks in place and appends oversized
replacements before the aligned ETOC. Nested blocks try CRILAYLA first and verify the result. The
type-1 data install is serialized with the repo PGD codec. A signed EBOOT is read back and compared.
The larger UMD CPK goes after the new data install. This is an experimental disc layout. Audit changed
and relocated assets for patch size and original data before a release. Do not distribute the ISO,
work directory, or executable. The separate identity path in build.py remains unchanged.
