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
| [disc.md](disc.md) | disc layout, PGD, CPK, XPCK, compression, EBOOT, growing files | fixed-layout ISO and all 38 CPKs byte-identical |
| [text.md](text.md) | encoding, markup, pointers, script banks, aliases | fresh-disc roundtrip and pool coverage verified, runtime limits open |
| [font.md](font.md) | XF fonts | metrics and pages verified by marker boot |
| [marker.md](marker.md) | edited disc, scope, measurement routes and limits | grown CPKs, signed EBOOT and marker text boot in PPSSPP |
| [debug.md](debug.md) | warp to any event, string viewer, play-data flags, controls | warps verified, chart opens without visited boxes |
| [graphics.md](graphics.md) | graphics-text survey | textures and movies listed; marker tour pending |
