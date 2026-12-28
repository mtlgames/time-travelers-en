# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 8. QA in the emulator, not started. Phases 0-7 done.
- **Build:** `python -X utf8 tools/build.py` -> `build/time_travelers_en.iso` (script, font, code patches in
  `tools/patches.py`, graphics, movies). Gate: `python -X utf8 tools/phase7.py`. Close the emulators before a build: a
  locked image keeps its old content and only the log says so.
- **Seen on the English disc:** it boots; all 67 debug scenes are reached
  (`warp.py regen tools/debug/scenes.tsv --iso build/time_travelers_en.iso --out work/qa/build/scenes --jobs 3`).
  Contact sheets were looked at for some of them only; this was not visual QA.
- **Phase 7 reviews** (`.harness/reviews/time-travelers-en-phase7*.md`): the Important findings of both rounds are fixed.
  The gate reads the program back from the disc (`tools/eboot_ranges.txt`: add a range with each new EBOOT patch),
  checks the ISO around the replaced files, compares the flow chart's title slots with its write log, pins the changed
  Lua code lines (`tools/code_edits.txt`; `python -X utf8 tools/disc_check.py pin` after a patch or a change to the text
  the patches carry) and fails on unlisted Japanese (`tools/jp_known.tsv`, one row per use: after a change that moves a
  record, pointer or Lua line, move its row and check the reason still holds). `%s`/`%d` widths are in
  `tools/reserve.py`. `batches.py lint` also measures every composed row, automatic ones included; a run of symbols
  wider than its box breaks between glyphs.
- **Two Minor findings, open (both reviews):** TIPS beside a picture are not balanced, so `TIP011` 000050 ends on "sky."
  alone and `TIP113` 000050 on "out." (`batches_core.stub` is switched off in `tools/batches.py`); rows exactly at the
  limit before a stored break (`C05A_0060:8` row 1, `H04A_3120:32` row 2, `S04A_1000:16` row 1; the first rows of
  `zan_define.lua:001ec5` and `001f59` at 330 px), where the game might add a break of its own (not seen in game).
- **Text changes** make reviews stale (`tools/phase6.py` then fails on review coverage): the steps are in the docstring of
  `tools/review.py`.
- **Earlier phases:** debug tool `tools/debug/warp.py` + `scenes.tsv`; boxes `tools/marker.py`, `docs/boxes.tsv`,
  `docs/re/marker.md`; script `script/*/*.json` (19,370 entries, `en`), `tools/gametext.py` makes the game's string;
  graphics `gfx/*.tsv` + `tools/gfx.py`, survey in `docs/re/graphics.md`; movies `tools/movie.py`, cache `work/mov/cache`.

## Phase 8: fix first

- **Spoken lines type too slowly and get cut off.** English appears at roughly one letter per 12 frames; in scenes timed
  by voice the next line starts before the text is complete (seen on S06A_2000a:0 with the string viewer, which puts one
  string in every slot, so confirm on the real line). Cause as understood: typing speed counts bytes / 2, so ASCII runs at
  half speed (not measured against the original). Needs an EBOOT patch: the Lua binding `Msg_SpeedSet` (0x88d866c ->
  0x89adec4 in a RAM dump) leads to the message object; `tools/debug/mipsre.py` disassembles.
- Not yet seen on screen: the end of a line that had no Japanese end mark (the "。" patch, `patches.eboot`), ① as a heart
  (S03A_3100:1), the scaled staff-roll rows, the outline chapter labels, the TIPS category centre, phone mail/diary/TIPS
  pages past the first, the phone status sentence, TIPS dates.

## Phase 8: check

- The list at the end of `docs/re/graphics.md`. ② is é.
- The French mail H03A_1120 (rows 1, 2, 4 are converted by the build).
- C06A_3220f_1:0: Kai seems to speak to the soldiers running in. C02A_3100:8: who lacks the item. C01A_0050:0: 彼, "him".
- Call files hold stage directions ("Makoto strikes a pose"). If any shows on screen, the name gives the reveal away.
- 75 movies were sampled at two frames only, and nobody listened to them: look for speech without subtitles. 12 of the 13
  subtitled movies have not been seen in the game.
- EBOOT 2ce5d8 キャラ has a 6-byte slot ("Cast") while graphics say "Character"; "ESS" at 2ce898 may be a compared key.
  The avant list text says "15:00 Preview", its graphics "Episode 2 Preview".
- One 41-character speech row drew nothing twice in the marker build (no record which). TIPS "By Name" sorts by Japanese
  reading order.
- Minor, from the last review of chapter 12: S03A_1110:2 could word "banishing every impure thought" like S03B_1160:3.

## Debug tool gaps

- Time travel chart boxes don't draw: their visited flag comes from play history (`docs/re/debug.md`). Set the flags (box
  `+0x5F`), or play a route that reaches boxes.
- Use the marker debug paths for TT Phone mail, diary, TIPS, subtitles and credits. The phone history list still needs a
  route with calls recorded. The string viewer shows event strings only, and only a few seconds of typing.
- A failed QTE ends on a black screen with a SAVE badge in a warped game (guess: the chart it should go to closes itself;
  try `!chart` first).

## Standing notes

- **Machine:** other agents share it: emulators fill the slots and memory runs out (a movie render failed with "paging file
  too small"). `--jobs 3`, and no movie render beside other big jobs. Long runs go through `trail.py`.
- **Not checked:** keyboard input in the PPSSPP window, and data precedence with an existing memory stick install.
- **Waiting on the user:** nothing blocking. Rulings D10-D18 in `docs/decisions.md` are the agent's defaults: change any.
