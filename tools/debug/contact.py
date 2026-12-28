"""Labelled contact sheets for the visual review: the id above each tile, tiles in script order.

    python -X utf8 tools/debug/contact.py SHOTS_DIR OUT_DIR NAME [--cols 2] [--rows 12] [--zoom 1.5] [--order FILE]

Sheets are OUT_DIR/NAME_<nnn>.png. --order: a file of tile names (png stems), one per line; default: name order. A sheet
whose pixels did not change is left alone, so its verdict stays valid (qa_gate.py goes by the hash)."""
import argparse
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
LABEL = 15


def sheets(shots, out, name, order=None, cols=2, rows=12, zoom=1.5):
    """shots: a folder of PNGs. Returns the sheet paths; sheets of NAME that are no longer needed are deleted."""
    font = ImageFont.truetype(str(ROOT / "fonts/FiraSans-Medium.ttf"), 12)
    names = order if order is not None else sorted(p.stem for p in shots.glob("*.png"))
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for start in range(0, len(names), cols * rows):
        part = names[start:start + cols * rows]
        tiles = []
        for stem in part:
            with Image.open(shots / f"{stem}.png") as im:
                tiles.append(im.convert("RGB").resize((round(im.width * zoom), round(im.height * zoom)), Image.LANCZOS))
        w, h = max(t.width for t in tiles), max(t.height for t in tiles) + LABEL
        lines = -(-len(tiles) // cols)
        sheet = Image.new("RGB", (cols * (w + 6) - 6, lines * (h + 4) - 4), (40, 0, 60))
        pen = ImageDraw.Draw(sheet)
        for i, (stem, tile) in enumerate(zip(part, tiles)):
            x, y = i % cols * (w + 6), i // cols * (h + 4)
            pen.text((x + 2, y), stem, font=font, fill=(255, 230, 0))
            sheet.paste(tile, (x, y + LABEL))
        path = out / f"{name}_{start // (cols * rows):03}.png"
        data = io.BytesIO()
        sheet.save(data, "PNG")
        if not path.exists() or path.read_bytes() != data.getvalue():
            path.write_bytes(data.getvalue())
        made.append(path)
    for old in out.glob(f"{name}_[0-9][0-9][0-9].png"):
        if old not in made:
            old.unlink()
    return made


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shots", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("name")
    ap.add_argument("--cols", type=int, default=2)
    ap.add_argument("--rows", type=int, default=12)
    ap.add_argument("--zoom", type=float, default=1.5)
    ap.add_argument("--order", type=Path)
    a = ap.parse_args()
    order = a.order.read_text(encoding="utf-8").split() if a.order else None
    print(len(sheets(a.shots, a.out, a.name, order, a.cols, a.rows, a.zoom)), "sheets")


if __name__ == "__main__":
    main()
