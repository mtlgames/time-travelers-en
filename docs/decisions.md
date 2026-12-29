# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why. D1-D8 are the owner's standing answers for all projects in this series.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-28 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first) |
| D2 | 2026-12-28 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons |
| D3 | 2026-12-28 | Credits | stay Japanese, translate | English |
| D4 | 2026-12-28 | Abbreviations | engine work first (default), abbreviate | Engine work first: full names and terms (skill default) |
| D5 | 2026-12-28 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the original Japanese logo stays only if it has no official English version |
| D6 | 2026-12-28 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through every checkpoint |
| D7 | 2026-12-28 | Review agent | claude, codex, opencode, antigravity | codex |
| D8 | 2026-12-28 | Existing saves | provided, none | None; the debug tool reaches every scene |
| D9 | 2026-12-28 | Logo and 3D scenery text (agent default under D5) | redraw, keep | Keep the logo (official: English with katakana under it) and world-art signs on 3D models and maps; translate every UI, caption, banner, card and picture that carries story or instructions (`docs/re/graphics.md`) |
| D10 | 2026-12-28 | Name spellings (agent default under D2) | fan patch, own romanisation | No official English exists: take spellings from the 2025 3DS fan patch where it has one (Soma Kamiya, Ressenti☆Man...), else the game's own ruby (Shirato, Suzukawa). None of its script text is used |
| D11 | 2026-12-28 | Route names (agent default) | "X Arc", plain nouns | Detective, Newscaster, Student, Con Artist, Ressenti☆Man, Time Traveler: they fit the menus in full |
| D12 | 2026-12-28 | Text wider than its box (agent default under D4) | shorten, widen the box | Three boxes are widened by the build instead: chapter outline labels 200 px, TIPS categories 65 px (Secrets), staff roll 460 px (`WIDER` in `tools/layout.py`). Phone dialogs are not widened: they are their own group, `phone_dialog`, measured at 330 px in `docs/boxes.tsv`. TIPS titles that still had to be shortened are in `docs/polish.md` |
| D13 | 2026-12-28 | People whose sex the Japanese leaves open (agent default) | guess, neutral | Neutral: "they", or a rewording. Yuri is male; the TT Phone player has no stated sex |
| D14 | 2026-12-28 | メール (agent default) | mail, email | "email" in the story, its TIPS and outlines; "mail" in TT Phone, where it is the name of the phone's own function |
| D15 | 2026-12-28 | Burned-in movie text (agent default under D5) | second subtitle track, repaint | Repaint the frames: the Japanese is removed from the picture and English drawn in the same place and timing; only the changed groups of pictures are re-encoded, files keep their size |
| D16 | 2026-12-28 | Staff-roll rows of four full names, up to 559 px in a 460 px row (agent default under D4) | initials, second row, scale down | Full names; the build scales a row wider than 460 px down to fit (`STAFF_MIN` in `tools/layout.py`). A second row would mean growing the game's roll table |
| D17 | 2026-12-28 | Movie subtitles too fast to read (agent default) | condense, regroup, linger | All three: a subtitle stays on into the silence after its line, back-to-back lines of one exchange share a cue (one row each), the rest is condensed. `tools/movie.py check` fails under 1 s or over 17.5 characters a second |
| D18 | 2026-12-28 | Lines shortened for fixed boxes: TIPS titles (one 232 px row), narration (2 rows), a few others (agent default) | engine work (scrolling title rows, a third narration row), keep shortened | Keep shortened: both need new engine code for about 70 lines whose meaning already came through review. Listed in `docs/polish.md` if the owner wants the engine work |
| D20 | 2026-12-29 | TIPS entries and Story So Far do not scroll: the box holds 6 Japanese rows, English needs up to 10 (agent default) | shorten about 300 texts, smaller font, closer rows | Closer rows: 22 px instead of 33 (the 11 px are for furigana) and a wider text column, so the full text stays. Four TIPS (033, 063, 172, 296) were also trimmed by a few words |
| D19 | 2026-12-29 | TT Phone history title: "date -- Call place" is 358 px at the longest place, the one-line row takes 324 (the widest Japanese) (agent default under D4) | widen the row, shorten | "date place" ("12/31/2002 in the Science Club room"): the list is the call history, so "Call" is repetition. Widening needs engine work on a row not yet seen on screen |
| D21 | 2026-12-29 | Lettering on 3D props (agent default under D9) | keep all as world art, redraw all, redraw what a close-up shows | Redraw what a close-up makes readable and the story needs (`gfx/props.tsv`); street signs, shop fronts, small print, badges and emblems stay |
| D22 | 2026-12-29 | TIPS category for キャラ: the program's slot holds 6 bytes (agent default) | move the string, "Cast" | "Cast" in the bracket of an entry, "Character" where it is drawn as a picture |
| D23 | 2026-12-29 | Text Log: English lines ran off the screen, the game breaks rows only at Japanese characters (agent default under D4) | shorten, smaller text, new code | New code (`tools/logwrap.py`): the log wraps at spaces |
| D24 | 2026-12-29 | TT Phone subtitles are off until the player finds the switch; the calls are voiced in Japanese only (agent default) | leave off, on from the start | On from the start; the switch still turns them off |
| D25 | 2026-12-29 | The last phone scene (Mikoto Kai, 35 voice clips) has no text in the original (agent default, like voiced FMVs) | leave without text, subtitle | Subtitled from `script/farewell.tsv`. The Japanese there was written down by speech recognition and checked by a second reader against sense, not by a listener: a Japanese speaker may want to hear it once |
| D26 | 2026-12-29 | Snack wrapper in TIP 233 (うめえ棒 / めんたい) | keep as world art, redraw | Redraw ("Umee Bo", "Mentai"): the picture opens full size and the entry is about the brand |
| D27 | 2026-12-29 | Staff notes left in the phone's date calls ("Makoto strikes a pose") show as subtitles in the original too (agent default) | keep as in the original, hide | Hide: they are directions for the animators, and the name in them gives the reveal away. The two notes that have a voice clip (a kiss) read "(Kiss)" |
