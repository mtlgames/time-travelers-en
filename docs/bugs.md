# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-29 playtest - time_travelers_en.iso sha1 a80104a01b65
Evidence: `work/playtest/08_ttp-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in b18d50a13b94) step 0007 - text - TT Phone opening cutscene - untranslated Japanese subtitle briefly flashes before the English subtitle "Hm?" (visible at f000450 in 0007.sheet1.png) - "ん？" (widened all 9 `TTP_Opening` cue margins in `gfx/movies.tsv`, re-rendered `TTP_Opening.pmf`, verified clean across all cue edges and re-checked in-game at `work/playtest/08_ttp_recheck/0000.sheet1.png` f000450)
- [x] (waived: faithful to JP 「未来には存在している」 in `sp_b01.bin:0001b0`, referring to the H-2A launch history existing in the future; passed batch and story review) step 0021 - wording - TT Phone incoming call choice - "It exists in the future" reads awkwardly after she says "The H-2A only just finished its test flights in 2002! No way it launched long ago." and before she replies "That story again? As if I'd believe it's the year 2026 over there." (expected something like "I'm in the future" / "This is the future") - "It exists in the future"

## 2026-12-29 playtest - time_travelers_en.iso sha1 a80104a01b65
Evidence: `work/playtest/04_hour16_h03-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: intentional per `docs/visual-qa-brief.md`, engine wraps Text Log dialogue in `「」` and chapter titles in `【】`) 04_hour16_h03 step 0009-0013 - text - Text Log - Japanese corner brackets `「` `」` wrap every spoken line in the Text Log instead of English quotation marks - `Yuri 「Yeah, yeah. But what's the cake for?」` / `Mikoto 「For eating, duh.」` / `Yuri 「Hey.」` / `Mikoto 「Oh, and you can't reach me on my phone.」`

## 2026-12-29 playtest - time_travelers_en.iso sha1 a80104a01b65
Evidence: `work/playtest/06_hour18_p05-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: intentional per `docs/visual-qa-brief.md`, engine wraps Text Log dialogue in `「」`) step 0004 (07_hour19_c06) - text - Text Log - Japanese corner brackets 「」 are used around spoken lines in the Text Log instead of English quotation marks - `Shindo 「Ngh!」` / `Hina 「Ah!」`

## 2026-12-29 playtest - time_travelers_en.iso sha1 a80104a01b65
Evidence: `work/playtest/02_hour14_c01-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: intentional per `docs/visual-qa-brief.md`, engine wraps Text Log dialogue in `「」`) step 0033-0035 (02_hour14_c01) - text - Text Log - Japanese corner quotation brackets `「` and `」` wrap spoken dialogue lines in the Text Log instead of English quotes - `Yurika「Can't you say anything funnier? You know, like, "I never heard about thiiis!"」` and `like that?」`
- [x] (waived: minor; `tools/logwrap.py` preserves explicit dialogue-box line breaks in the narrower Text Log column with no clipping or overflow) step 0033-0035 (02_hour14_c01) - wording - Text Log - Dialogue line with an embedded newline re-wraps in the narrower Text Log column, leaving an orphan single-letter word on its own line - `...I joined TV Five because I wanted to be` / `a` / `newscaster on News Terminal.`
- [x] (waived: minor; `navi.xa` footer label spacing matches adjacent Confirm/Back prompts, remains legible, and passed Phase 8 visual QA) step 0015 (03_hour15_r02) - wording - Options footer - The right arrow of the horizontal D-pad icon slightly touches/overlaps the `S` of `Settings` in the bottom button legend - `Cursor Move [D-pad]Settings Confirm Back`
