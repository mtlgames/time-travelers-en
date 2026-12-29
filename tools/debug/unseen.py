"""Which redrawn story pictures did no shot of the art tour catch? Run from the repo root, after tools/debug/arttour.py.

    python -X utf8 tools/debug/unseen.py        score, picture, best shot, events; lowest scores first

The changed part of each picture is searched in the shots of its events. Under about 0.6 look yourself: the picture may
flash by between two shots (film those seconds frame by frame), or lie on a 3D model, or be a flash screen without a
clear edge (-1), which this can't match."""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageChops

sys.path[:0] = ["tools/debug", "tools"]
import arttour
import gfx
import level5

EXTRACT = Path("work/extract")
new = gfx.edits()
paths = {}
for p in new:
    if p.startswith("sep/") and "/TTP/" not in p:
        paths.setdefault(Path(p).stem, p)
where = {}
for event, names in arttour.pictures().items():
    for n in names:
        where.setdefault(n, []).append(event)
shots = {}


def frames(event):
    if event not in shots:
        out = []
        for f in sorted(Path("work/qa/art/shots", event).glob("*.png")):
            try:
                out.append((f.stem, np.asarray(Image.open(f).convert("L"))))
            except OSError:
                pass
        shots[event] = out
    return shots[event]


def templates(path):
    """The changed part of each texture, as it lies on the screen, over grey."""
    old_file, new_file = (EXTRACT / path).read_bytes(), new[path]
    old, made = dict(level5.textures("x", old_file)), dict(level5.textures("x", new_file))
    try:
        quads = [q for _, rows in level5.sprites(new_file) for q in rows]
    except Exception:
        quads = []
    for name in made:
        if made[name] == old.get(name):
            continue
        a, b = level5.imgp(old[name]).convert("RGBA"), level5.imgp(made[name]).convert("RGBA")
        box = ImageChops.difference(a, b).getbbox(alpha_only=False)
        if not box:
            continue
        for u0, v0, u1, v1, x0, y0, x1, y1 in quads or [(0, 0, *b.size, 0, 0, *b.size)]:
            c = max(u0, box[0]), max(v0, box[1]), min(u1, box[2]), min(v1, box[3])
            if c[2] - c[0] < 6 or c[3] - c[1] < 6:
                continue
            part = b.crop(tuple(map(int, c)))
            sx, sy = (x1 - x0) / max(1, u1 - u0), (y1 - y0) / max(1, v1 - v0)
            part = part.resize((max(4, round(part.width * sx)), max(4, round(part.height * sy))))
            yield name, part


result = []
for stem, events in sorted(where.items()):
    best = (-1, "", "")
    for name, part in templates(paths[stem]):
        ink = part.getchannel("A").point(lambda v: 255 * (v > 100)).getbbox()
        if not ink:
            continue
        part = part.crop(ink)
        x, y = max(0, (part.width - 440) // 2), max(0, (part.height - 240) // 2)
        part = part.crop((x, y, min(part.width, x + 440), min(part.height, y + 240)))
        ground = Image.new("RGBA", part.size, (70, 70, 70, 255))
        t = np.asarray(Image.alpha_composite(ground, part).convert("L"))
        if t.std() < 3:
            continue
        for event in events:
            for shot, grey in frames(event):
                score = float(cv2.matchTemplate(grey, t, cv2.TM_CCOEFF_NORMED).max())
                if score > best[0]:
                    best = (score, shot, name)
    result.append((*best, stem, " ".join(events)))
for score, shot, name, stem, events in sorted(result):
    print(f"{score:.2f}\t{stem}\t{shot}\t{events}")
