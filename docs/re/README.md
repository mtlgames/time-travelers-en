# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | disc layout, PGD, CPK, XPCK, compression, EBOOT, growing files | fixed-layout ISO and all 38 CPKs byte-identical, growth untested |
| [text.md](text.md) | encoding, markup, cfg.bin/pck pointers, where every string lives, sizes | formats of cfg.bin verified; flo, scn, TTP layouts open |
| [font.md](font.md) | XF fonts | table layout verified; glyph records open |
| [debug.md](debug.md) | warp to any event, string viewer, play-data flags, controls | warps verified; time chart not reachable yet |
| [graphics.md](graphics.md) | graphics-text survey | textures and movies listed; marker tour pending |
