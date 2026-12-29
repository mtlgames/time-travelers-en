"""Contact sheets of every different texture of the 3D models and maps: where Japanese that a player can read may hide.

    python -X utf8 tools/debug/props.py [--people] [--out work/qa/props] [--data work/extract]

OUT/index.tsv: number, width, height, the files and picture names that hold the texture. OUT/sheets/props_NNN.png: labelled
tiles, biggest textures first in their own sheets. --people: the models of people instead (mc, mb, sb); their clothes and
badges hold text too, and the camera closes in on one of them."""
import argparse
import collections
import hashlib
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import level5  # noqa: E402

WIDE, HIGH = 1440, 1500


def collect(data, kinds):
    """{hash: (image, [place])}; places are "file image"."""
    found, broken = {}, []
    files = [p for kind in kinds for top in ("sep/*", "mem") for p in data.glob(f"{top}/psp/{kind}/**/*")]
    for path in sorted(p for p in files if p.is_file()):
        try:
            pictures = [(name, level5.imgp(data)) for name, data in level5.textures(path.name, path.read_bytes())]
        except (ValueError, KeyError, IndexError, AssertionError) as error:
            broken.append((path, error))
            continue
        for name, picture in pictures:
            picture = picture.convert("RGBA")
            key = hashlib.sha1(picture.tobytes() + repr(picture.size).encode()).hexdigest()
            found.setdefault(key, (picture, []))[1].append(f"{path.relative_to(data).as_posix()} {name}")
    return found, broken


def tile(picture):
    """On grey, so white and black letters on nothing both show; small ones doubled."""
    zoom = 2 if max(picture.size) <= 128 else 1
    back = Image.new("RGBA", picture.size, (110, 110, 110, 255))
    back.alpha_composite(picture)
    solid = picture.convert("RGB")  # the colours below a zero alpha: some props keep their picture there
    both = Image.new("RGB", (picture.width * 2 + 2, picture.height), (60, 0, 60))
    both.paste(back.convert("RGB"), (0, 0))
    both.paste(solid, (picture.width + 2, 0))
    shown = both if picture.getextrema()[3][0] < 250 else solid
    return shown.resize((shown.width * zoom, shown.height * zoom), Image.Resampling.NEAREST)


def sheets(numbered, out):
    font = ImageFont.load_default(12)
    page = Image.new("RGB", (WIDE, HIGH), (60, 0, 60))
    draw, x, y, row, count = ImageDraw.Draw(page), 0, 0, 0, 0
    for number, picture in numbered:
        shown = tile(picture)
        if shown.width > WIDE:
            shown = shown.resize((WIDE, shown.height * WIDE // shown.width))
        if x + shown.width > WIDE:
            x, y, row = 0, y + row, 0
        if y + shown.height + 14 > HIGH:
            page.save(out / f"props_{count:03}.png")
            page = Image.new("RGB", (WIDE, HIGH), (60, 0, 60))
            draw, x, y, row, count = ImageDraw.Draw(page), 0, 0, 0, count + 1
        draw.text((x, y), str(number), fill=(255, 255, 0), font=font)
        page.paste(shown, (x, y + 14))
        x, row = x + shown.width + 4, max(row, shown.height + 18)
    page.save(out / f"props_{count:03}.png")
    return count + 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--people", action="store_true")
    ap.add_argument("--out", type=Path, help="default: work/qa/props, with --people work/qa/people")
    ap.add_argument("--data", type=Path, default=ROOT / "work/extract")
    a = ap.parse_args()
    a.out = a.out or ROOT / "work/qa" / ("people" if a.people else "props")
    (a.out / "sheets").mkdir(parents=True, exist_ok=True)
    for old in (a.out / "sheets").glob("props_*.png"):
        old.unlink()
    found, broken = collect(a.data, ("model/mc", "model/mb", "model/sb") if a.people else ("model/it", "map"))
    pictures = sorted(found.values(), key=lambda f: (-f[0].height, f[1][0]))
    with (a.out / "index.tsv").open("w", encoding="utf-8", newline="\n") as f:
        for number, (picture, places) in enumerate(pictures):
            f.write(f"{number}\t{picture.width}\t{picture.height}\t{' | '.join(places)}\n")
    made = sheets([(n, p) for n, (p, _) in enumerate(pictures)], a.out / "sheets")
    print(f"{len(pictures)} textures on {made} sheets, {len(broken)} files without a readable texture")
    print(collections.Counter(f"{p.suffix} {type(e).__name__}" for p, e in broken))


if __name__ == "__main__":
    main()
