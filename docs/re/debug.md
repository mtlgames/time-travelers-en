# Debug tool (`tools/debug/`)

`warp.py regen tools/debug/scenes.tsv` | `warp.py go EVENT` | `warp.py string EVENT:INDEX` | `events.py [EVENT]` |
`trail.py NAME EVENT|STATE STEP..` (long play, a shot and state per step) |
`bp.py EVENT|STATE ROUTE ADDR.. [--read/--write ADDR]` (which code runs).
Addresses are in RAM for the dump in `rom.sha1`, run by PPSSPPHeadless.

| Finding | State |
|---|---|
| New Game starts the event named in a buffer filled before the title menu (`0x08AFA53C`: u32 1, then the name). Writing another name there starts that event. `warp.py` finds it by signature | verified: `P02A_0000`, `P01A_1100`, `S03A_1020`, `H06A_3210b`, `M07B_4100`, `P01A_0010_SEL_P01A_00` start and their text table is in RAM |
| Events of the prologue after `A01A_0000` (`A01A_0020`, `A01A_0030`) hang on an empty title card when warped to; reach them by playing from `A01A_0000` | verified by shots |
| Event names: `txt/event/pck/*.pck` members are keyed by CRC32 of the name; names from the file list, `tt1.flo`, EBOOT and `tt1*.scn` resolve 1406 of 1407 (one in R03 open) | verified |
| The running event's cfg.bin sits in RAM unchanged (the whole member), so repointing its string offsets shows any of its strings in the game's own box (`warp.py string`) | verified by shots |
| Play data: two slot records of `0x43C` bytes (slot 0 at `0x08B0EB44`); byte `+0x1AC` = "TT Phone open" (EBOOT `IsOpenTTPhone` at `0xC9F6C`). Setting it before the title reloads gives CLEAR on the load screen and the mode select | verified by shots |
| Controls: circle confirm, cross back, Start main menu, D-pad left recap; rotation QTEs take a D-pad circle right, up, left, down (`qte_renda.lua` `PAD_ROLL`) | verified / read in Lua |
| Main menu "time travel chart" sets menu result 18; the main-menu state (`0x08951848`) turns it into state 4/3 and the chart object's step machine (`0x089380AC`, step at `+0x14`) runs. Its init (`0x089383D0`) exits at once (step 34) on a warped game: `0x08931A20` finds no chart with a box and the chapter is not M07 (`0x0893726C`) | verified by breakpoints (`bp.py`) |
| `warp.py` route step `!chart` nops `0x0893728C` (that M07 check) and `0x089386D0` (the call that rebuilds the box list from reached boxes only): the chart opens with header, footer, timeline and controls help (Start). Boxes still don't draw: their visited flag (box `+0x5F`) comes from play history | screens verified by shots; boxes open |
| TT Phone: after `!clear`, mode select right > birthday > intro > one choice > a call that "cannot connect"; cross there lands on the phone home (`Tel`, `Quit`; the other items are `???` until the TT Phone story advances, so mail and diary lists are not reached) | verified by shots |
| After a failed QTE (bad end) the screen stays black with a blinking SAVE badge for 40k+ frames, no button helps; `user_main` keeps looping (not a thread hang). Reproduced: `P02A_0000`, plain circle presses, about 60 of them. State: `work/states/chart_black.ppst` (`trail.py chart work/states/chart_black.ppst "600 -"`) | verified; cause unknown (guess: chart data a warp never set up) |
| Code addresses: `GetTimeChartResult` `0x088BB5D0`, `SetTimeChartChara` `0x088BB610`, `FlowchartInitBox` in `0x0892DD98`; the chart state constants (`STATE_TIMECHART*`) are registered for Lua at `0x088BFA60`. `tools/debug/mipsre.py` reads a RAM dump | read in disassembly |
| `menu_charasel_*.lua` is the screen before the chart; `menu_mainmenu.lua` entry 1 refuses with `TT1_NOT_OPEN_TIMECHART` only while `IsTimeMuddiness()` | read in Lua |
| Counters: `0x088A3B84` reads every Lua and game counter. `88a3b84=03e00008; 88a3b88=24020001` makes all of them 1: the Avant-Title & Preview list and the main menu of seven items appear | verified by shots |
| TT Phone debug: Lua `_TTP_DEBUG=true` turns on every icon, mail, TIPS entry and diary page; then Square + Circle opens the dress-up screen, Triangle + Circle the last scene and its credits (`stages.py` `phone`, `dress`, `phone_roll`) | verified by shots |
| The forced chart (`!chart`) can't be left: Triangle or Cross hangs the game, there is no play data to go back to | verified by shots |
| Guide 12 and "TIME STOP LIFTED!" belong to `C01A_1123_SEL_C01A_10` after the right choice; guides 29 and 30 use a notice window instead of the portrait (`C05A_2080e`) | verified by shots |

QA tours: `phase8.py tour` runs them all. `viewer.py` (story lines), `boxview.py` (every other string, stages in `stages.py`),
`tips.py`, `arttour.py` (events with redrawn pictures and the QTE banners), `menutour.py` (menus, recap, log, phone, prologue),
`props.py` (textures of 3D props), `moviescan.py` (frames of every movie); `sheets.py` and `contact.py` make the sheets.
