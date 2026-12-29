# Playtester brief - Time Travelers (PSP, English)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/time_travelers_en.iso`), a session dir of your own, and a goal. Optional:
  `--sav` (a stage save) or `--state` to start near the scene. A savestate from an older build can show stale or
  garbled text: when the first screens of a `--state` start look wrong, say so instead of filing them.
- Turn budget (default 40-60 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes below, and `glossary.md` for binding character/term names (read long files in parts with StartLine/EndLine).
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
Run from the repo root (`C:\Users\nathan\Documents\translation\time-travelers-en`):
```
python -X utf8 tools/skill.py play.py SESSION --rom build/time_travelers_en.iso --wait 2550   # cold boot past install notice
python -X utf8 tools/skill.py play.py SESSION --rom build/time_travelers_en.iso --state PATH --wait 60  # start from savestate
python -X utf8 tools/skill.py play.py SESSION circle --wait 120                               # press Circle, wait 120 frames
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 200 --every 60       # dialogue: several pages + sheets
python -X utf8 tools/skill.py play.py SESSION --back 2                                        # undo 2 steps
```
Each call prints one PNG path (and contact sheets when `--every` is used). Read the PNG(s), then decide the next press.
Never read a PNG in the same batch of tool calls as the command that makes it.
- PSP buttons: `circle`, `cross`, `square`, `triangle`, `ltrigger`, `rtrigger`, `start`, `select`, `up`, `down`, `left`, `right`.
- **Circle confirms, Cross goes back/cancels.** Start opens the Main Menu (during story play; does nothing on the title screen).
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 120`. Pressing `circle` while text types completes the line
  instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 200` (or `240`) plus `--every 60` so every page is seen
  in contact sheets; read every sheet. Size the batch to end before a timed choice or QTE.
- `--back` reuses step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row): try `cross`, `start`, or `--back` and take another path. Note it if a player would
  get stuck too.

## Watch for (each shot)
- Japanese left on screen (kana, kanji, full-width letters), except the intentional items below;
- garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word; stray control codes
  (`<W15>`, `<WV30>`, `</TIP>`, `\n`, `%s`); an empty box where text belongs;
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that lies, a choice whose answer
  doesn't match the question;
- freezes, black screens, a cursor that doesn't move, input that does nothing.

## Intentional / not bugs in Time Travelers
- The official `TIME TRAVELERS` logo with katakana under it, and background 3D scenery signs/posters/papers (D9);
- The kana emblem `る` on Ressenti☆Man's helmet/belt, `肉` on a forehead, blurred far-away clothes lettering;
- Light-blue words in dialogue (TIPS glossary links; pressing Square opens them), the small wait triangle at line end,
  and a heart glyph inside a line;
- PSP firmware system dialogs (save/load confirmation) following the emulator's system language;
- In a warped game (not played from the beginning), failing a QTE can land on a black screen with a SAVE badge (known
  warp limitation in `docs/status.md`), and the Time Travel Chart cannot be opened normally without play history.

## Genre notes (Time Travelers, PSP visual novel / sound novel)
- Every run without an existing memstick save shows a data-install notice on cold boot (~2550 frames, dismiss with `circle`).
- Controls during story play:
  - `circle`: advance text / confirm choice
  - `square`: open linked TIPS term when a blue term is on screen (or view TIPS)
  - `triangle`: open Text Log (scroll up/down with D-pad, `cross` to close)
  - `left` (D-pad): Story So Far (chapter outline / recap)
  - `start`: Main Menu (Time Travel Chart, Time Stop List, TIPS, Options, Beginner's Guide / Help, Return to Title)
  - `rtrigger` / `ltrigger`: auto/skip play
- Choices can be timed (watch the timer bar). QTEs show button prompts on screen (mash, rhythm, direction, or rotation:
  `right`, `up`, `left`, `down`).
- TT Phone (unlocked after clearing): `circle` confirms, `cross` backs out, D-pad moves between icons/options. Subtitles
  are enabled by default.
- Once per new menu, open entries and back out; read every dialogue page in the goal range.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.ppst`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). If no issues were found, write `None.`.
### Notes
Controls and screens verified, for the next playtester.
