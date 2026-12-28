# Debug tool (`tools/debug/`)

`warp.py regen tools/debug/scenes.tsv` | `warp.py go EVENT` | `warp.py string EVENT:INDEX` | `events.py [EVENT]`.
Addresses are in RAM for the dump in `rom.sha1`, run by PPSSPPHeadless.

| Finding | State |
|---|---|
| New Game starts the event named in a buffer filled before the title menu (`0x08AFA53C`: u32 1, then the name). Writing another name there starts that event. `warp.py` finds it by signature | verified: `P02A_0000`, `P01A_1100`, `S03A_1020`, `H06A_3210b`, `M07B_4100`, `P01A_0010_SEL_P01A_00` start and their text table is in RAM |
| Events of the prologue after `A01A_0000` (`A01A_0020`, `A01A_0030`) hang on an empty title card when warped to; reach them by playing from `A01A_0000` | verified by shots |
| Event names: `txt/event/pck/*.pck` members are keyed by CRC32 of the name; names from the file list, `tt1.flo`, EBOOT and `tt1*.scn` resolve 1406 of 1407 (one in R03 open) | verified |
| The running event's cfg.bin sits in RAM unchanged (the whole member), so repointing its string offsets shows any of its strings in the game's own box (`warp.py string`) | verified by shots |
| Play data: two slot records of `0x43C` bytes (slot 0 at `0x08B0EB44`); byte `+0x1AC` = "TT Phone open" (EBOOT `IsOpenTTPhone` at `0xC9F6C`). Setting it before the title reloads gives CLEAR on the load screen and the mode select | verified by shots |
| Controls: circle confirm, cross back, Start main menu, D-pad left recap; rotation QTEs take a D-pad circle right, up, left, down (`qte_renda.lua` `PAD_ROLL`) | verified / read in Lua |
| The time travel chart opened from the main menu after a warp returns at once; after a bad end it stays black with the SAVE badge (all graphics backends) | seen; cause not proven (guess: the chart has no visited nodes after a warp) |
