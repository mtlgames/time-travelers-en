"""Contact sheets of exported textures, each labelled with its id, for the graphics survey.

    python -X utf8 tools/texsheet.py INDEX.tsv OUTPREFIX [PATH_REGEX]

INDEX.tsv is the one `level5.py png` writes; PATH_REGEX keeps the textures whose first path matches it.
"""
import os
import re
import sys

from PIL import Image, ImageDraw

CELL, LABEL, COLS, ROWS = 256, 12, 6, 4


def main(index, prefix, pattern=""):
    first = {}
    with open(index, encoding="utf-8") as f:
        for line in f:
            key, _, _, label = line.rstrip("\n").split("\t")
            first.setdefault(key, label)
    picked = sorted((label, key) for key, label in first.items() if re.search(pattern, label))
    for page in range(0, len(picked), COLS * ROWS):
        sheet = Image.new("RGB", (COLS * CELL, ROWS * (CELL + LABEL)), (90, 0, 90))
        draw = ImageDraw.Draw(sheet)
        for i, (label, key) in enumerate(picked[page:page + COLS * ROWS]):
            x, y = i % COLS * CELL, i // COLS * (CELL + LABEL)
            tex = Image.open(os.path.join(os.path.dirname(index), key + ".png")).convert("RGBA")
            tex.thumbnail((CELL, CELL))
            back = Image.new("RGBA", tex.size, (96, 96, 96, 255))
            sheet.paste(Image.alpha_composite(back, tex), (x, y + LABEL))
            draw.text((x + 2, y), f"{key} {label.split('psp/')[-1][-34:]}", fill=(255, 255, 0))
        sheet.save(f"{prefix}{page // (COLS * ROWS)}.png")
    print(len(picked), "textures,", -(-len(picked) // (COLS * ROWS)), "sheets")


if __name__ == "__main__":
    main(*sys.argv[1:])
