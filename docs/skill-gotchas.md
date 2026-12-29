# Skill gotchas

- `references/pipeline.md` Extract — a byte-exact Shift-JIS roundtrip hid seven UTF-8 PSP utility errors behind hex escapes. Inspect every escape and check other encodings.
- `references/platform-psp.md` — scan Lua `string.char(0xNN,...)` lists and `.qte` scripts too. Both contain menu or choice text on this disc.

- `references/platform-psp.md`: `cpk.rebuild` duplicates shared TOC extents and omits pre-ETOC padding on Time Travelers. Group by offset and align the ETOC (see `tools/build.py`).

- `references/platform-psp.md`: `pyeboot.decrypt` takes two paths, not bytes: `import pyeboot.decrypt;
  pyeboot.decrypt(eboot_path, elf_path)`.
- `references/platform-psp.md`: Level-5 PSP `IMGP` = tile table of 8x8 tiles that rebuilds a PSP-swizzled buffer
  (16x8-byte blocks); decoder in time-travelers-en `tools/level5.py`.
- `references/platform-psp.md`: `psp.py`'s 30 s WebSocket timeout fails runs on a machine full of other emulators; set
  `run.ws.s.settimeout(180)` and advance in short `run_to` hops.
- `references/emulator-qa.md`: PSP has no `scene_states.py`; a warp tool can drive `psp.Run` directly (time-travelers-en
  `tools/debug/warp.py`: scene list, RAM proof, shot and state per scene).
- `references/platform-psp.md`: `psp.Run.run_to` resumes past breakpoints silently; to see hits, loop on
  `cpu.status`/`cpu.runUntilTime` yourself and read `pc` at each stop.
- `references/platform-psp.md`: PPSSPPHeadless's debugger can patch EBOOT code in RAM (`memory.write`; it takes effect)
  and stop on data (`memory.breakpoint.add` with address, size, read/write), which finds the code behind a screen that
  closes itself (time-travelers-en `tools/debug/bp.py`).
- `references/platform-psp.md`: rea has no MIPS provider on Windows; dump user RAM (relocations applied) and read it
  with capstone (time-travelers-en `tools/debug/mipsre.py`).
- `references/platform-psp.md` Level-5 IMGP 512-wide 4bpp pages have 128 bytes of tile indices per **eight** rows. Using that as a row stride rendered vertical stripes.
- `references/platform-psp.md` TT1 uses a full-width space to split a title, and the dialogue parser consumes bare ASCII <. Preserve the separator and alias literal angle brackets.
- `references/emulator-qa.md` A PPSSPP debugger session can keep logging after an invalid read. Record the PID and add a wall timer to custom routes even with socket timeouts.
- `references/pipeline.md` A TIP resource can hide the first lines of an otherwise valid message. Keep the directive and reserve the image rectangle when generating markers.
- `references/emulator-qa.md` Shorter markers changed when Time Stop was ready. Wait for the Hint button or an extra Circle press can miss the entire screen.
- `references/pipeline.md` The repo's `skill.SCRIPTS` is a string. Convert it to a Path before joining script names with the slash operator.
- `references/translation.md` A codex review can write its report and never exit, and one that dies leaves an empty file: give each agent a time limit, and accept a report only if it holds its Assessment heading. An agent count is not a report count.
- `references/translation.md` Reviewers that see one line with 2 neighbours "fix" deliberate name swaps (まこと / みこと). Compare twin files before taking such a finding.
- `references/translation.md` The story pass still found a wrong grammatical subject in a two-man gag after a clean batch review: a silent subject needs the whole scene.
- `references/pipeline.md` §Checks: break rows with each variable at its widest value (from the code that substitutes it), not at the width of "%s".
- `scripts/jp_left.py` On a PSP disc with Lua and .qte source, a byte scan reports thousands of comment runs: scan string literals, string pools and live pointers, and clear a C string's old tail in the build.
- `references/platform-psp.md` PMF text burned into frames: re-encode only the closed groups of pictures that hold it and refill the old packets, so the file keeps its size and layout. Seeking with ffmpeg `-ss` in a PMF gives broken frames: decode from the start.
- `references/platform-psp.md` An erase box must end when the Japanese has faded: a few frames too long cuts into the picture that follows. Compare the first frames after every cue with the original.
- `references/graphics.md` PIL's `getbbox()` on RGBA ignores colour under zero alpha: use `getbbox(alpha_only=False)` to compare textures.
- `references/emulator-qa.md` Parallel ffmpeg and x264 jobs fail with "paging file too small" when other agents fill the memory: keep finished pieces in a cache so a rerun goes on from there.
- `references/pipeline.md` A disc build that ends while an emulator holds the image open fails at the last copy and leaves the old image in place. Check the image's time (or its bytes) before trusting a screenshot, and build to a new name or close the emulators first.
- `references/pipeline.md` §Checks: a rebuilt PSP disc may put a grown file at the end, so compare disc files by name, not by listing order.
- `references/pipeline.md` §Width gate: a group without a row limit passes any height. "Scrolls" in a box note must be seen on screen: here nothing scrolled, and 300 texts ran off the bottom until phase 8.
- `references/platform-psp.md` Level-5 menus come in near copies (`menu_tip.lua` in scenes, `menu_tipslist4.lua` from the list): search the whole script folder for the line you patch.
- `references/platform-psp.md` A breakpoint on the engine's set-text function gives an exact log of every string drawn, and lets a tool replace the string or its spacing in RAM: layout ideas can be tried without a build.
- `references/emulator-qa.md` PPSSPP log-only breakpoints count hits but send nothing over the WebSocket: stop and resume instead.
- `references/pipeline.md` Parallel numpy workers fail with MemoryError when other agents fill the commit limit: set `OPENBLAS_NUM_THREADS=1`.
- `references/emulator-qa.md` §Debug tool: a text log (backlog) wraps its lines with its own rules, in our game only at Japanese characters, and English ran off the screen unseen until late in phase 8. Open it in the first engine spike.
- `references/emulator-qa.md` §Text coverage: "the string was set" does not prove it was visible. Compare the shot with the same box holding an empty string, and fail two different strings that give the same picture.
- `references/emulator-qa.md` §Visual QA: sheet density decides what a reviewer finds: 24 boxes at 1.5 times the size found 7 of 7 planted faults, 42 at game size missed two.
- `references/graphics.md` Two copies of one texture in different archives: the later redraw silently overwrote the first until the check compared them.
- `references/graphics.md` An animated caption can run off the screen although its texture is right: look at it in motion.
- `references/graphics.md` §Survey: textures of 3D props and maps hold readable story text too (letters, boards, a phone's display): list every different texture in sheets and play the scenes that use them.
- `references/platform-psp.md` A PRX lists every absolute word in its relocation table: a word with no entry can be rewritten freely, a word with one can't. Room for new code: a longer block of the same function written shorter, or code an earlier patch jumps over. Capstone needs CS_MODE_MIPS32, not R2, to show `ins`.
- `references/platform-psp.md` Poke a code word in RAM over the debugger before building: PPSSPP picks it up at once, so a one-word fix is proven in a minute.
- `scripts/hooks/guard_bash.py` rejects the whole command when a heredoc holds an escape and a write, also for throwaway files.
- `references/pipeline.md` Key a viewer's "already shot" memory on font, text and the program's bytes, not on the image's date: a rebuild for the gate must not make every shot old.
- `references/graphics.md` §Video: burned-in subtitles can be typed letter by letter and scroll when they wrap; one clean plate per line leaves ghosts. Track each letter (`tools/burned.py`).
- `references/emulator-qa.md` §Text coverage: a voiced scene with no text at all is invisible to every text check. Compare the voice clips in the sound bank with the scenes that carry text.
- `references/translation.md` §Voiced FMV: local Whisper large-v3 wrote down 35 clean game voice clips well enough to translate; have the review agent judge the Japanese by sense.
- `references/platform-psp.md` An extra text object may break the heap of a scene much later: play the scene to its end, not only its first line. The soft edge of this engine's text draws a picture per string: one more in a full scene hung it at the third line.
- `references/emulator-qa.md` A full disk leaves zero-byte shots that a "done" list still counts: look for tiny PNGs after a tour, and check free space before a build.
- `scripts/vqa.py` with codex starts every MCP server of the codex settings per call: 12 jobs took all 20 threads and stopped the emulators. Put a `codex` wrapper with `-c mcp_servers.NAME.enabled=false` first on PATH.
- `references/graphics.md` §Survey: zoomed pictures of a glossary (TIPS) need their own look; a snack wrapper with the brand in Japanese was missed until the review of phase 8.
- `scripts/vqa.py` waits for ever when a child of one codex call keeps the pipe open after the answer is written, and writes no verdict file at all. The answers are in `vqa_raw/`; a time limit per call and a verdict file per finished chunk would help. Both codex traps are solved here by `tools/codex/` (first on PATH: no MCP servers, output to a file, a time limit).
- `references/emulator-qa.md` §Visual QA: a one-shot-a-second tour misses pictures shown for a quarter second. Search each redrawn picture in the shots of its scene (template match) and film the misses frame by frame.
- `references/emulator-qa.md` A stage saved a fixed number of frames after a random wait (a phone that rings) is right by luck. Wait for the event itself (the text being set), then step back.
- `references/graphics.md` §Survey: start from a list of every folder that holds textures, with counts, and tick each one off. Two folders (324 story stills, 412 chart pictures) were never in the survey, and no gate can notice that. A survey's "stays as scenery" list needs a second look too: the banner over a joke ending sat in it.
- `references/graphics.md` §Survey: a reviewer misses small writing at 50 textures a sheet; 12 to 36 a sheet found it.
- `references/graphics.md` §Edit: PIL's `rotate` defaults to NEAREST: pass BICUBIC for slanted lettering, or it comes out ragged.
- `references/graphics.md` §Edit: identical copies of a texture can sit in archives with different sprite cells; English that fits one file is cut in the other. Compare the cells of every copy (`tools/debug/cutcells.py`).
- `references/graphics.md` §Edit: lettering on a 3D sign must keep the original's ink width, not fill the texture: the camera may frame just the Japanese (a billboard with the key question was cut at both edges).
- `references/emulator-qa.md` §Visual QA: before ruling an "issue" with "as in the original", film the original at that spot (`arttour.py EVENT --iso "rom/Time Travelers.iso" --out work/qa/orig`). One such ruling here would have been wrong.
- `references/emulator-qa.md` Two tours in a row write the same log names: delete the old logs before waiting on them, or the wait reads the last run.
- `references/pipeline.md` Run the build's own gate before the tours, not after: a late fix in the gate changes the image and every film is old.
- `references/platform-psp.md` Nested CPKs inside a PGD-encrypted install file (`TT1MEM.DNS`): even a 1–2 KB overflow in one nested CPK appends that whole 14–43 MB nested CPK at a new PGD offset, re-encrypting it and blowing up the xdelta patch. Use Huffman-8 (`level5._huff8`) on font/tile tables, longest-match CRILAYLA, and in-place hole packing (`edited_disc.archive`) so every nested CPK and the UMD CPK keep their exact original offsets.
- `references/pipeline.md` §Release: when every file on a 1.2 GB PSP ISO keeps its original offset, `xdelta3 -B 67108864 -W 16777216` matches 100% of unchanged bytes with <300 MB RAM; passing `-B <full 1.2 GB ISO size>` OOMs on shared 16 GB machines. Also put `--force` in `docs/status.json`'s Phase 9 `release.py` check command so a harness re-run doesn't fail on the already-created release zip.
- `references/platform-psp.md` PMF movie subtitle cues: check 2–6 frames before `first` and after `last` on every cue, not only the middle; a 2-frame early fade-in in `TTP_Opening.pmf` flashed `ん？` before `Hm?` and was caught by the agent playtest.
- `references/emulator-qa.md` §Visual QA: harnesses and `guard_bash.py`'s `work/qa/**/manifest.tsv` glob expect `work/qa/manifest.tsv`, not only `work/qa/<part>.manifest.tsv`; when splitting visual QA into per-part manifests, also write the combined `work/qa/manifest.tsv` (here via `tools/phase8.py combine` / `sheets`).
- `references/pipeline.md` §Release: `clean.py` deletes `build/`, and `qa_gate.py check` then calls every sheet STALE ("is now missing"). It also deletes agent-written scripts under `work/gfx/` that were never copied to `tools/`. Afterwards re-apply the released patch to get the playable image back; copy such scripts out first.
