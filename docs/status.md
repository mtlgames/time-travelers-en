# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Build pending: everything is translated and redrawn, nothing of it is in the shipped ISO yet. Phases 0-6 done.
- **Done, phases 1-5:** recon (`docs/re/`), debug tool (`tools/debug/warp.py` + `scenes.tsv`, 67 scenes from a cold boot),
  byte-identical rebuild (`tools/build.py`, still an unedited disc), extraction (940 banks in `script/`), marker disc and
  measured boxes (`tools/marker.py`, `docs/boxes.tsv`, `docs/re/marker.md`).
- **Phase 6 verified:** `python -X utf8 tools/phase6.py` (script check and lint, story-pass verdicts, graphics, movies,
  review coverage, survey). The third review's four findings are fixed (D16, D17; `docs/review-dismissed.tsv`).
  The merged prologue subtitles were seen in rendered frames, not yet in the emulator.
  - Script: 19,370 entries in `script/*/*.json`, field `en`, flowing English. `tools/gametext.py` turns it into the game's string.
    114 batches and 56 chapters reviewed by codex, every finding applied or ruled out (`tools/review.py`, `tools/findings.py`).
    A text change makes its chapter's verdict stale: the steps are in the docstring of `tools/review.py`.
  - Graphics: `gfx/*.tsv` through `tools/gfx.py`; `gfx.edits()` gives the build 197 files. Survey in `docs/re/graphics.md`.
  - Movies: 13 `.pmf` through `tools/movie.py`; `movie.edits()`. Cached in `work/mov/cache`; `avant_title` takes 5 minutes
    after a change of an A01A line (its subtitles come from `script/`).
  - `tools/gfx_disc.py --movies` put the redraws on a disc with the original text: it boots, and 10 menu scenes and the first minute
    of the prologue movie were seen in the emulator. The other textures and 12 movies have not been seen in the game.
    Close the emulators before a build: a locked image keeps its old content and only the log says so.

## Phase 7: what the build must do

- Put `script/`, `gfx.edits()` and `movie.edits()` (add `umd/` before its paths, as `tools/gfx_disc.py` does) through
  `tools/edited_disc.py`. The marker build (`tools/marker.py`) has the font extension and the signed EBOOT to reuse.
- **Widened boxes** the texts already count on (`WIDER` in `tools/layout.py`):
  - `menu_outline.lua` chapter labels need their own x, further left (`text_hen01 = env:Text_CreateSet(label, x, ...)`; the
    hour is at x=340, the longest Japanese label starts at 180).
  - `menu_staffroll.lua`: scale a row wider than 460 px down to 460 (D16; both the Text and Text3D rolls).
  - `menu_tip.lua`: category centre `Pos_SetVal(314.0)` and its later copy about 5 px left; the bracket in `tipview.xa` already
    moved 10 px left. Staff roll 460 px, phone dialogs 330 px.
- **Lua and EBOOT text glue:** `"Mikoto is "..place..", "` needs its spaces (zan_define 000d85, 00d76b). Birthday and TIPS dates
  end in "." (sp_z01.bin:000140). `getTipsSaveData`/`getDebugTipsSaveData` in zan_flows.lua put a Japanese date (年/月/日。) in `%s`:
  make it English; tips.bin:0007a4 expects a full date ending in a period; in 0007bc 0007c8 0008dc 0008ec 0008fc 000988 00098c
  000998 `%s` is only the day number ("day %s of this month"). EBOOT 2ce5d8 キャラ has a 6-byte slot ("Cast") while graphics say
  "Character". EBOOT 2ce898 "ESS" may be a compared key. The avant list text says "15:00 Preview", its graphics "Episode 2 Preview".
  `phone_tips_title` rows contain `$\n`: check that split() trims.
- **Engine, wanted:**
  - Typing speed counts bytes / 2, so ASCII appears at half speed: small EBOOT patch (find it with `tools/debug/mipsre.py`).
  - The engine appends "。" to spoken lines without end punctuation: check with English.
  - Narration boxes show 2 rows a page, `<B>` waits inside a page, Latin text never wraps by itself. A third row would free the trimmed
    lines in `docs/polish.md`.
  - One 41-character speech row drew nothing, twice: find out why.
  - Phone diary, mail and TIPS pages hold 5 rows: longer texts need extra pages (`tools/insert.py` phone()).
  - TIPS "By Name" sorts by Japanese reading order: check the sort key.
- **Limits:** Lua rows can grow; EBOOT rows keep their byte slots; chart titles 91 bytes; `tt1.flo` has fixed records. Keep the
  ENDLESS save keys and the Time Stop delimiter. Audit moved CPK assets before release.
- `docs/polish.md`: every line ticked or ruled by the end of phase 7.

## To check on screen (phase 8)

- The list at the end of `docs/re/graphics.md`. ① should be a heart, ② is é ("~" stands in for ① in S03A_3100:1, S03Q_3080:1).
- The French mail H03A_1120 (rows 1, 2, 4 are converted by the build).
- C06A_3220f_1:0: Kai seems to speak to the soldiers running in. C02A_3100:8: who lacks the item. C01A_0050:0: 彼, "him".
- Call files hold stage directions ("Makoto strikes a pose"). If any shows on screen, the name gives the reveal away.
- 75 movies were sampled at two frames only, and nobody listened to them: look for speech without subtitles.

## Debug tool gaps, needed before phase 8

- Time travel chart boxes don't draw: their visited flag comes from play history (`docs/re/debug.md`). Set the flags (box `+0x5F`),
  or play a route that reaches boxes.
- Use the marker debug paths for TT Phone mail, diary, TIPS, subtitles and credits. The phone history list still needs a route with
  calls recorded. The string viewer shows event strings only.
- A failed QTE ends on a black screen with a SAVE badge in a warped game (guess: the chart it should go to closes itself; try
  `!chart` first).

## Standing notes

- **Machine:** other agents share it: emulators fill the slots and memory runs out (a movie render failed with "paging file too
  small"). `--jobs 3`, and no movie render beside other big jobs. Long runs go through `trail.py`.
- **Not checked:** keyboard input in the PPSSPP window, and data precedence with an existing memory stick install.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Rulings D10-D15 in `docs/decisions.md` are the agent's defaults: change any.
