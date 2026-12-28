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
