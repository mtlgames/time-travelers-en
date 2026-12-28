"""The labelled sheets the visual reviewer reads, from the shots of viewer.py and boxview.py, in script order.

    python -X utf8 tools/debug/sheets.py [KIND ..]        ("lines" or a group of boxview.py; default: all with shots)

Output: work/qa/sheets/<kind>/<kind>_<nnn>.png, 1.5 times the game's size: at that size, with about 24 text boxes on a
sheet, the reviewer found all of 7 planted faults; with 42 boxes at game size it missed two. A sheet whose pixels did not
change keeps its verdict."""
import argparse
from pathlib import Path
import re
import sys

from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent))
import contact  # noqa: E402
import viewer  # noqa: E402
import warp  # noqa: E402

QA = warp.ROOT / "work/qa"
ZOOM, WIDE, HIGH, MOST = 1.5, 1480, 1840, 24


def order(shots, entries):
    """Names of the shots in script order: ID, ID_a (before it), ID_p<n> (pages)."""
    parts = {}
    for path in shots.glob("*.png"):
        stem, part = re.fullmatch(r"(.*?)(_a|_p\d+|)", path.stem).groups()
        parts.setdefault(stem, []).append((int(part[2:] or 0) if part.startswith("_p") else part != "_a", path.stem))
    return [name for _, e in entries for _, name in sorted(parts.get(re.sub("[:?]", "_", e["id"]), []))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kinds", nargs="*")
    a = ap.parse_args()
    places = {"lines": QA / "lines/shots", **{p.name: p for p in sorted((QA / "boxes/shots").glob("*")) if p.is_dir()}}
    entries = viewer.entries()
    for kind in a.kinds or places:
        shots = places[kind]
        groups = ("event", "narration") if kind == "lines" else (kind,)
        names = order(shots, [r for r in entries if viewer.marker.group(r[1]) in groups])
        if not names:
            continue
        with Image.open(shots / f"{names[0]}.png") as first:
            w, h = first.size
        cols, rows = max(1, int(WIDE / (w * ZOOM))), max(1, int(HIGH / (h * ZOOM + contact.LABEL)))
        rows = min(rows, MOST // cols)
        made = contact.sheets(shots, QA / "sheets" / kind, kind, names, cols, rows, ZOOM)
        print(f"{kind}: {len(names)} shots, {len(made)} sheets of {cols} x {rows}")


if __name__ == "__main__":
    main()
