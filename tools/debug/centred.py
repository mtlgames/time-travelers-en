"""Are the texts the game centres in the middle of their box? Reads the shots of boxview.py, needs no emulator.

    python -X utf8 tools/debug/centred.py [--shots work/qa/boxes/shots] [--tol 5]

Measures every row of every shot with the skill's inkbox.py and prints the rows whose left and right margins differ by
more than --tol px (twice the shift). A row without ink (a notice of one row) doesn't count, a group whose shots hold no
ink at all fails. Exit 1 if a row is off. Call subtitles are left out: their white letters lie on a bright picture
(visual QA reads them)."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import inkbox  # noqa: E402

WHITE, BLACK, YELLOW, ORANGE, GREY = (255, 255, 255), (0, 0, 0), (255, 180, 0), (255, 170, 130), (120, 120, 120)
CARD = [((0, 60, 480, 24), WHITE)]
NOTICE = "the rows inside the blue window"
RED = {"menu_load.lua_0027ef", "menu_load.lua_004d9a", "menu_save.lua_002d65", "menu_save.lua_0054d6"}  # "ENDLESS": END is red
# group: (x, y, width, height) of each row in its crop (boxview.BOXES), and the colour of its letters
ROWS = {
    "chart": CARD, "character": CARD, "chapter": CARD,
    "choice": [((8, 20, 264, 26), YELLOW), ((8, 116, 264, 26), WHITE)],
    "ending": [((60, 86, 360, 22), WHITE)],
    "hint": [((20, 50, 440, 100), ORANGE)],  # centred as a block, its rows start at the same x
    "menu": NOTICE, "system": NOTICE,
    "dialog_option": [((60, 46, 360, 20), GREY), ((60, 82, 360, 20), WHITE)],
}


def notice_rows(pixels, depth, width, height):
    """[(rect, ink)] of the rows of black letters inside the blue window of a notice."""
    blue = [y for y in range(height) if pixels[y][2 * depth + 2] > 110]
    inked = [y for y in blue[2:-2] if any(max(pixels[y][x * depth:x * depth + 3]) < 60 for x in range(20, width - 20))]
    starts = [y for y in inked if y - 1 not in inked]
    ends = [y for y in inked if y + 1 not in inked]
    return [((10, top, width - 20, end - top + 1), BLACK) for top, end in zip(starts, ends) if end - top > 5]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shots", type=Path, default=ROOT / "work/qa/boxes/shots")
    ap.add_argument("--tol", type=int, default=5)
    a = ap.parse_args()
    bad = 0
    for group, rows in ROWS.items():
        measured = off = 0
        for shot in sorted((a.shots / group).glob("*.png")):
            width, height, depth, pixels = inkbox.read_png(shot)
            if shot.stem in RED:
                continue
            for rect, ink in notice_rows(pixels, depth, width, height) if rows is NOTICE else rows:
                margins = inkbox.margins(pixels, depth, rect, 90, None, ink)
                if margins is None:
                    continue
                measured += 1
                if abs(margins[0] - margins[1]) > a.tol:
                    off += 1
                    print(f"{group}/{shot.stem} y {rect[1]}: left {margins[0]}, right {margins[1]}")
        print(f"{group}: {measured} rows measured, {off} off centre")
        bad += off or not measured
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
