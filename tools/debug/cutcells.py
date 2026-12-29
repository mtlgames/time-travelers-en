"""Redrawn pictures whose other copies on the disc use sprite cells that cut through the English (c04a_0230_c26 did).

    python -X utf8 tools/debug/cutcells.py [GROUP..]

gfx.py check looks at the file named in gfx/<group>.tsv only. A copy of the texture in another archive may show other
parts of it. Prints every cell edge of such a copy that has ink on both sides; look at each one in the game."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gfx  # noqa: E402
import level5  # noqa: E402

COPIES = gfx.ROOT / "work/gfx/copies.json"


def cells(path):
    data = gfx.archive(path)
    if data[:4] != b"XPCK":
        return set()
    return {tuple(round(v) for v in quad[:4]) for _, quads in level5.sprites(data) for quad in quads}


def crossed(alpha, box):
    """Rows (or columns) where ink runs across an edge of the cell."""
    u0, v0, u1, v1 = box
    w, h = alpha.size
    u1, v1, px, out = min(u1, w), min(v1, h), alpha.load(), {}
    for name, at in (("left", u0), ("right", u1)):
        if 0 < at < w:
            out[name] = sum(px[at - 1, y] > 90 and px[at, y] > 90 for y in range(max(v0, 0), v1))
    for name, at in (("top", v0), ("bottom", v1)):
        if 0 < at < h:
            out[name] = sum(px[x, at - 1] > 90 and px[x, at] > 90 for x in range(max(u0, 0), u1))
    return {k: n for k, n in out.items() if n > 1}


def look(group):
    pictures = gfx.render(group)[0]
    same = {}
    for places in json.loads(COPIES.read_text(encoding="utf-8")).values():
        for path, image in places:
            same[path, image] = places
    out = []
    for (path, image), picture in pictures.items():
        alpha, own = picture.convert("RGBA").getchannel("A"), cells(path)
        if alpha.getextrema()[0] > 90:
            continue  # an opaque picture has no ink to follow
        for other, other_image in same.get((path, image), []):
            for box in sorted(cells(other) - own) if other != path else ():
                cut = crossed(alpha, box)
                if cut:
                    out.append(f"{group}: {other} {other_image} (drawn as {path}): cell {box} cuts {cut}")
    return out


if __name__ == "__main__":
    names = sys.argv[1:] or gfx.groups()
    with ProcessPoolExecutor(4) as pool:
        for lines in pool.map(look, names):
            for line in lines:
                print(line)
