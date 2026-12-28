# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| Normal, telop, staff roll and phone FNTP01 fonts | Player's Time Travelers PSP 1.04 disc | Original game assets | Read locally only, audit the release delta | Marker | Preserve original glyphs, borrow missing Latin from normal faces |
| Punctuation masks | Original work in tools/latin.py | Repository licence | Yes | Missing ASCII | Five-bit patterns doubled for 14-pixel ink |
