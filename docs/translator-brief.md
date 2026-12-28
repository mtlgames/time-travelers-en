# Translator brief - Time Travelers (PSP, 2012)

You translate part of the Japanese script of Time Travelers into English for a fan patch. It is a voiced cinematic
thriller: one day in Tokyo 2031, five leads, terrorists in skull masks, time loops, and a lot of comedy.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents and do not write a script that produces translations.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.
Don't look up or use any existing English translation of this game.

## Read first
1. `docs/style-reference.md` - character voices and approved pairs. Match them.
2. `docs/synopsis.md` - plot, who is who and the late reveals. Don't give a reveal away early.
3. `build/terms_<batch>.txt` - binding glossary rows for the batch (full table and rulings in `glossary.md`).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>form<TAB>limit<TAB>Japanese`, in story order: use neighbours for context.
- form: `speech` (voiced subtitle, by the speaker), `thought` (the route lead's text box), `narration` (third person),
  `chart` (scene title), `choice`, `ending` / `stop_list` (bad-ending title), `hint`, `tip_title`, `tip`, `help`, ...
- Ids such as `C02A_1030_SEL_...` follow a choice; `...B_...` scenes are the branches that lead to bad endings.
- limit is the soft target in characters for the whole entry (`~106`), `free` where the box scrolls, plus a byte limit
  where the slot is fixed. `check` measures real pixels.
- `漢字(カナ)`: the word is read as the kana in brackets, e.g. 現実(リアル).
- ` / ` marks a line break in the original after a sentence or list row.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`. The symbols `☆ ♪ é` are
allowed where the original has them. No `[ ]`.
- Write each entry as flowing text. **Rows are broken for you**; write `\n` only where a break carries meaning (list
  rows, a new paragraph in TIPS or mail). Never pad with spaces.
- For `speech`, write only the spoken words: no speaker name, no outer quotes.
- **Codes.** Keep every `<...>` code, once each. `<W15>` and `<WV60>` are waits timed to the voice: put them at the same
  point of the sentence (start, pause or end). `<B>` waits for a button press between two parts: write
  `First part. <B>Second part.` `<TIP123>words</TIP>` is a link: wrap the English words with the same meaning.
  `<ICON"font_18"><BLANK18>` is one button picture: keep the pair together. `<I>` ends a page.
- `$` in phone article titles separates two titles: keep it. `%s`, `%d`: keep, same order.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a long line: `python -X utf8 tools/batches.py fit "text" --id <id>`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay
  so the joke still lands (no translator notes).
- Speech is heard while it is read: natural, spoken, no longer than needed. It must fit the voiced line, so prefer the
  short idiomatic wording. Three rows is the hard maximum; aim for two.
- Keep the speaker audible. Old men's じゃ/のう/ワシ, rough ぜ/ねぇ/やがる, feminine わよ/のね, drawls and stutters must
  turn into English devices, not vanish.
- Thought lines follow the Japanese person: the lead's own voice is "I"; a line that names the lead in third person
  stays third person, past tense.
- Titles (`chart`, `ending`, `tip_title`): short, no final period, capitalised as titles; Hina's ～です titles keep her
  presenter voice.
- Choices: short and parallel, one row, no period unless it is a quoted line.
- Names and terms exactly as in the glossary; never abbreviate to fit. If a line can't fit without losing meaning, keep
  the meaning, shorten the wording as far as you can and report it as `LONG: id`.
- Honorifics stay, hyphenated. Western name order.
- Yuri is male. The TT Phone player has no stated sex.

## Mistakes seen in reviews
- (none yet)

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
