# Time Travelers (PSP) English Translation — v{VERSION}

Unofficial English fan translation of **Time Travelers** (PSP, Level-5, 2012).
No pre-patched ROMs or ISOs are distributed; you must supply your own unmodified Japanese UMD ISO dump.

## Supported Base ISO

*Time Travelers (Japan)* (`NPJH50597`, disc version `1.04`; Redump):
- **Base ISO:** {BASE}
- **MD5:** `ff66a1628385c829812983d319c5c92b`
- **Patched ISO:** {PATCHED}

If your dump is compressed as `.cso`, decompress it to `.iso` first (`maxcso --decompress`).

## How to Patch

Apply `Time_Travelers_EN_v{VERSION}.xdelta` to your clean Japanese ISO with **xdelta3** (3.1.0+):

```sh
xdelta3 -d -B 67108864 -s "Time Travelers.iso" Time_Travelers_EN_v{VERSION}.xdelta time_travelers_en.iso
```

GUI tools such as Delta Patcher also work; verify the patched ISO matches the size, CRC32, and SHA-1 above.

## Translation Status

| Part | Status |
|---|---|
| Dialogue & story (all 35 chapters, choices, recaps, endings) | Translated |
| Menus, TIPS (447 entries), Help, Options, Time Stop List, Time Travel Chart | Translated |
| TT Phone (post-game calls, mail, diary, Net TIPS, dress-up, farewell scene) | Translated (subtitles on by default; final scene subtitled) |
| Title buttons, UI graphics, QTE banners, TV captions, story art, flashbacks, TIPS pictures, readable 3D props | Translated (official logo with katakana subtitle and 3D world-art signs kept) |
| Movies (13 `.pmf` videos with burned-in Japanese, incl. prologue and previews) | Repainted in English |
| Credits roll (main story & TT Phone) | Translated |
| Voice acting | Original Japanese audio with English subtitles |
| PSP system dialogs (save/load, keyboard) | Firmware-controlled (follows console/emulator language) |

## Playing Notes

- **Tested in PPSSPP only** (PPSSPP v2.0.2 / PPSSPPHeadless qa-4 on Windows, default settings, no texture packs or cheats). Real PSP / PS Vita (Adrenaline) hardware has not been tested yet, though the ISO ships a signed `~PSP` EBOOT and keeps all changes inside the image.
- **Cold-boot the patched ISO.** Do not load savestates from the Japanese disc or an earlier patch version.
- **Data Install:** If you already have Data Install files from the Japanese disc on your Memory Stick, delete them before playing (or re-install from the patched ISO) so the game reads the English data.

## Known Issues

- TIPS "By Name" sorts in the original Japanese reading order.
- About 35 TIPS list titles and ~40 fixed-box lines are condensed to fit fixed boxes; two picture-beside-text TIPS (`TIP011`, `TIP113`) end on a single orphan word.
- The final TT Phone farewell scene (35 voice clips, unsubtitled in the original) was subtitled from speech-recognized Japanese transcripts checked for sense; corrections from Japanese speakers are welcome.
- The red warning monitors in the opening movie still show Japanese under their English headline, and the Text Log puts spoken lines in Japanese brackets (`「」`).

## Credits & Licence

- Tools and English translation: MIT (<https://github.com/mtlgames/time-travelers-en>).
- Fonts: Fira Sans, Anton, Patrick Hand, PT Serif (SIL OFL 1.1).
- Character spellings align with the 2025 3DS fan patch where applicable (no script text reused).
- Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google).
- Time Travelers is (c) Level-5. This project is unofficial and not affiliated with Level-5. Do not share pre-patched ISOs.
