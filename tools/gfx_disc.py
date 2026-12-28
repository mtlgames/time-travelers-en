"""Test disc with only the redrawn graphics on the original game, to look at them before the full build exists.

    python -X utf8 tools/gfx_disc.py [GROUP...] [--movies]     build/time_travelers_gfx.iso (all groups by default)
"""
import sys
from pathlib import Path

import edited_disc
import gfx

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "build/time_travelers_gfx.iso"

if __name__ == "__main__":
    work = ROOT / "work/gfx/disc"
    work.mkdir(parents=True, exist_ok=True)
    names = [a for a in sys.argv[1:] if a != "--movies"]
    changes = gfx.edits(names or None)
    if "--movies" in sys.argv:
        import movie
        changes.update({f"umd/{path}": data for path, data in movie.edits().items()})
    print(len(changes), "files changed", flush=True)
    edited_disc.build(ROOT / "work/extract", work, changes, ISO)
    print(ISO.relative_to(ROOT).as_posix())
