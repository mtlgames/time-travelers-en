"""Text drawn as graphics: redraw it in English from gfx/<group>.tsv, check it, hand the files to the build.

    python -X utf8 tools/gfx.py cells FILE [FILE...]     sprites of a texture archive: quad, texture cell, screen place;
                                                         writes work/gfx/cells/*.png (3x, every cell outlined)
    python -X utf8 tools/gfx.py ink FILE IMAGE [x,y,w,h] rows and runs of drawn pixels, with their commonest colours
    python -X utf8 tools/gfx.py draw GROUP...            gfx/out/<group>/*.png and before/after sheets *_cmp.png
    python -X utf8 tools/gfx.py check [GROUP...]         every rule below, for all groups by default

Rows of gfx/<group>.tsv (tab separated, 5 columns, # starts a comment):

    file   image  rect      style                    text
    @name  -      -         font=sans-b size=12 ...  a named style, used by later rows as "@name key=value ..."
    F      000    x,y,w,h   style                    clear the rect, then draw the text in it (\\n = new line, - = none)
    F      000    quad 12.0 u=x,y,w,h s=x,y,w,h      give quad 0 of index buffer 012 a new texture cell / screen place

F is a path under work/extract without that prefix; * may stand for part of a name. A texture outside an archive
has the image "-". Every identical copy of a texture elsewhere on the disc gets the same picture.

Style keys: font (sans-m sans-s sans-b sans-x sans-mi sans-bi, cond-m cond-s cond-b cond-bi, xcond-m xcond-s xcond-b,
serif serif-b impact hand), size and min (pixels: from size down to min until it fits, a condensed cut of the same font is
tried before a smaller size), fill=RRGGBB[AA] or top:bottom gradient, stroke=WIDTH:RRGGBB[AA], glow=RADIUS:RRGGBB[AA],
shadow=DX,DY:RRGGBB[AA], align=l|c|r, valign=t|m|b, spacing, tracking, pad, skew (0.2 = slanted), xscale, rot=DEGREES
(clockwise, any angle), opacity (0-1), wrap=1 (break lines to the width),
clear=alpha (default) | none | fill:RRGGBB[AA] | rows | cols (each row or column takes the pixel just outside the rect) |
inpaint[:LEVEL] (light letters over art; LEVEL = least brightness of a letter, default 170) | from:X,Y (copy that area) |
strokes:BY[,SPREAD[,WINDOW[,warm]]] (dark letters over art, see strokes()) | scan:N (a screen with scan lines, see scan()).
"""
from concurrent.futures import ProcessPoolExecutor
import fnmatch
import functools
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import zipfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import level5

# numpy reserves hundreds of MB for one BLAS thread per core, in each worker; nothing here uses them
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

ROOT = Path(__file__).resolve().parents[1]
EXTRACT = ROOT / "work/extract"
GROUPS = ROOT / "gfx"
FONTS = {
    "sans-m": "FiraSans-Medium", "sans-s": "FiraSans-SemiBold", "sans-b": "FiraSans-Bold", "sans-x": "FiraSans-ExtraBold",
    "sans-mi": "FiraSans-MediumItalic", "sans-bi": "FiraSans-BoldItalic",
    "cond-m": "FiraSansCondensed-Medium", "cond-s": "FiraSansCondensed-SemiBold", "cond-b": "FiraSansCondensed-Bold",
    "cond-bi": "FiraSansCondensed-BoldItalic", "xcond-m": "FiraSansExtraCondensed-Medium",
    "xcond-s": "FiraSansExtraCondensed-SemiBold", "xcond-b": "FiraSansExtraCondensed-Bold",
    "serif": "PTSerif-Regular", "serif-b": "PTSerif-Bold", "impact": "Anton-Regular", "hand": "PatrickHand-Regular"}
NARROWER = {"sans-m": "cond-m", "sans-s": "cond-s", "sans-b": "cond-b", "sans-x": "cond-b", "sans-bi": "cond-bi",
            "cond-m": "xcond-m", "cond-s": "xcond-s", "cond-b": "xcond-b"}
KEYS = {"font", "size", "min", "fill", "stroke", "glow", "shadow", "align", "valign", "spacing", "tracking", "pad", "skew",
        "xscale", "rot", "opacity", "wrap", "clear"}


@functools.cache
def font(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / (FONTS[name] + ".ttf")), size)


def colour(text):
    if len(text) not in (6, 8):
        raise ValueError(f"colour {text}")
    return tuple(bytes.fromhex(text.ljust(8, "f")))


def numbers(text):
    return tuple(int(n) for n in text.split(","))


# ---- pictures

@functools.cache
def archive(path):
    return (EXTRACT / path).read_bytes()


def texture(path, image):
    data = archive(path)
    return data if image == "-" else dict(level5.xpck(data))[image + ".xi"]


@functools.cache
def original(path, image):
    return level5.imgp(texture(path, image)).convert("RGBA")


def star(draw, x, y, size, fill, width):
    """The outlined star of Ressenti☆Man: none of the fonts has it."""
    import math
    middle, r = (x + size / 2, y + size / 2), size / 2
    points = [(middle[0] + (r if i % 2 == 0 else r * 0.45) * math.sin(i * math.pi / 5),
               middle[1] - (r if i % 2 == 0 else r * 0.45) * math.cos(i * math.pi / 5)) for i in range(10)]
    draw.line(points + points[:2], fill=fill, width=max(1, width), joint="curve")


def length(text, face, tracking):
    plain = text.replace("☆", "")
    stars = len(text) - len(plain)
    return face.getlength(plain) + stars * face.size * 0.8 + tracking * max(len(text) - 1, 0)


def wrapped(text, face, tracking, width):
    out = []
    for part in text.split("\n"):
        line = ""
        for word in part.split(" "):
            more = f"{line} {word}" if line else word
            if line and length(more, face, tracking) > width:
                out.append(line)
                more = word
            line = more
        out.append(line)
    return out


def layer(text, style, name, size, width):
    """The text with stroke, glow and shadow on its own transparent picture, cropped to the ink."""
    slant, squeeze = float(style.get("skew", 0)), float(style.get("xscale", 1))
    scale = 4 if slant or squeeze != 1 else 1
    face = font(name, size * scale)
    tracking = float(style.get("tracking", 0)) * scale
    lines = wrapped(text, face, tracking, width * scale / squeeze) if "wrap" in style else text.split("\n")
    line = round(size * 1.2 + float(style.get("spacing", 0))) * scale
    side = 8 * scale + int(size * scale)
    wide = int(max(length(s, face, tracking) for s in lines)) + 2 * side
    high = line * len(lines) + 2 * side
    stroke, edge = style.get("stroke", "0:000000").split(":")
    stroke = float(stroke) * scale

    def ink(grow):
        mask = Image.new("L", (wide, high))
        draw = ImageDraw.Draw(mask)
        for i, s in enumerate(lines):
            room = wide - 2 * side - length(s, face, tracking)
            x = side + {"l": 0, "c": room / 2, "r": room}[style.get("align", "c")]
            base = side + i * line + size * scale
            pieces = [s] if not tracking and "☆" not in s else list(s)
            for piece in pieces:
                if piece == "☆":
                    cell = size * scale * 0.72
                    star(draw, x + size * scale * 0.04, base - cell, cell, 255, round(size * scale / 12 + 2 * grow))
                    x += face.size * 0.8 + tracking
                else:
                    draw.text((x, base), piece, font=face, fill=255, anchor="ls", stroke_width=grow)
                    x += face.getlength(piece) + tracking
        return mask

    body = ink(0)
    masks = [body] + ([ink(stroke)] if stroke else [])
    if slant:
        masks = [m.transform(m.size, Image.AFFINE, (1, slant, -slant * high / 2, 0, 1, 0), Image.BICUBIC) for m in masks]
    if scale > 1:
        masks = [m.resize((max(1, round(wide * squeeze / scale)), high // scale), Image.LANCZOS) for m in masks]
    top, _, bottom = style.get("fill", "ffffff").partition(":")
    paint = Image.new("RGBA", masks[0].size, colour(top))
    box = masks[0].getbbox() or (0, 0, 1, 1)
    if bottom:
        a, b, draw = colour(top), colour(bottom), ImageDraw.Draw(paint)
        for y in range(paint.height):
            t = min(max((y - box[1]) / max(box[3] - box[1] - 1, 1), 0), 1)
            draw.line((0, y, paint.width, y), fill=tuple(round(p + (q - p) * t) for p, q in zip(a, b)))

    def inked(mask, value):
        flat = value if isinstance(value, Image.Image) else Image.new("RGBA", mask.size, value)
        flat = flat.copy()
        flat.putalpha(ImageChops.multiply(flat.getchannel("A"), mask))
        return flat

    out = Image.new("RGBA", masks[0].size)
    if "glow" in style:
        radius, tint = style["glow"].split(":")
        soft = masks[-1].filter(ImageFilter.GaussianBlur(float(radius))).point(lambda v: min(255, v * 2))
        out.alpha_composite(inked(soft, colour(tint)))
    if "shadow" in style:
        place, tint = style["shadow"].split(":")
        dx, dy = numbers(place)
        out.alpha_composite(inked(ImageChops.offset(masks[-1], dx, dy), colour(tint)))
    if stroke:
        out.alpha_composite(inked(masks[1], colour(edge)))
    out.alpha_composite(inked(masks[0], paint))
    # the baseline grid, not the ink, sets the height: labels of one class then line up
    if "glow" in style:
        out = out.crop(out.getbbox() or (0, 0, 1, 1))
        return out, out.size
    edges = out.getbbox() or (0, 0, 1, 1)
    return out.crop(edges), (edges[2] - edges[0], edges[3] - edges[1])


def wipe(image, rect, how):
    x, y, w, h = rect
    kind, _, value = how.partition(":")
    if kind == "alpha":
        image.paste((0, 0, 0, 0), (x, y, x + w, y + h))
    elif kind == "fill":
        image.paste(colour(value), (x, y, x + w, y + h))
    elif kind == "rows":
        for row in range(y, y + h):
            image.paste(image.getpixel((x - 1 if x else x + w, row)), (x, row, x + w, row + 1))
    elif kind == "cols":
        for col in range(x, x + w):
            image.paste(image.getpixel((col, y - 1 if y else y + h)), (col, y, col + 1, y + h))
    elif kind == "from":
        u, v = numbers(value)
        image.paste(image.crop((u, v, u + w, v + h)), (x, y))
    elif kind == "inpaint":
        import typeset
        return typeset.inpaint(image, (x, y, x + w, y + h), white_min=int(value or 170))
    elif kind == "strokes":
        return strokes(image, rect, *value.split(","))
    elif kind == "scan":
        return scan(image, rect, int(value))
    elif kind != "none":
        raise ValueError(f"clear={how}")
    return image


def strokes(image, rect, by, spread=1, window=21, warm=None):
    """Repaint dark strokes drawn on paper: pixels `by` darker than the median of the `window` px around them (more than
    twice as wide as a stroke), plus `spread` px, take the colours from around them. A negative `by`: light strokes, that
    much brighter. warm: only brownish ones, on a bluish picture."""
    import numpy as np
    whole, side = image, int(window) + 8
    corner = max(0, rect[0] - side), max(0, rect[1] - side)
    image = whole.crop((*corner, min(whole.width, rect[0] + rect[2] + side), min(whole.height, rect[1] + rect[3] + side)))
    x, y, w, h = rect[0] - corner[0], rect[1] - corner[1], *rect[2:]
    colours = np.array(image).astype(float)
    grey = image.convert("RGB").convert("L")
    small = max(1, int(window) // 21)
    around = grey.reduce(small).filter(ImageFilter.MedianFilter(21)).resize(grey.size, Image.BILINEAR)
    darker = np.array(around).astype(int) - np.array(grey)
    mask = darker > int(by) if int(by) > 0 else darker < int(by)
    if warm:
        mask &= colours[..., 0] >= colours[..., 2]
    area = np.zeros(mask.shape, bool)
    area[y:y + h, x:x + w] = True
    mask &= area
    sides = ((1, 0), (-1, 0), (1, 1), (-1, 1))
    for _ in range(int(spread)):
        mask = area & np.logical_or.reduce([mask] + [np.roll(mask, s, a) for s, a in sides])
    known = ~mask
    for _ in range(40):
        near = [(np.roll(known, s, a), np.roll(colours, s, a)) for s, a in sides]
        total = sum(k.astype(int) for k, _ in near)
        new = mask & ~known & (total > 0)
        colours[new] = (sum(v * k[..., None] for k, v in near)[new].T / total[new]).T
        known = known | new
    for _ in range(8):  # smooth the seams of the four fronts
        colours[mask] = (sum(np.roll(colours, s, a) for s, a in sides) / 4)[mask]
    whole = whole.copy()
    whole.paste(Image.fromarray(colours.clip(0, 255).round().astype("uint8"), "RGBA"), corner)
    return whole


def scan(image, rect, period):
    """Fill the rect from the rows just above and below it, line by line in a pattern of `period` rows (a screen)."""
    import numpy as np
    x, y, w, h = rect
    out = np.array(image).astype(float)
    part = out[:, x:x + w]
    for row in range(y, y + h):
        t = (row - y + 1) / (h + 1)
        above, below = y - period + (row - y) % period, y + h + (row - y - h) % period
        part[row] = part[above] * (1 - t) + part[below] * t
    return Image.fromarray(out.clip(0, 255).round().astype("uint8"), "RGBA")


def paint(image, rect, style, text):
    """(picture, how the text was set) or an error when it doesn't fit at the smallest size."""
    x, y, w, h = rect
    if min(rect) < 0 or x + w > image.width or y + h > image.height or not w or not h:
        raise ValueError(f"rect {rect} outside the {image.size} texture")
    image = wipe(image, rect, style.get("clear", "alpha"))
    if not text:
        return image, "cleared"
    pad, turn = int(style.get("pad", 0)), int(style.get("rot", 0))
    inner = (w - 2 * pad, h - 2 * pad)
    if turn in (90, 270):
        inner = inner[::-1]
    size = int(style["size"])
    for px in range(size, int(style.get("min", max(size - 1, 7))) - 1, -1):
        name = style.get("font", "sans-b")
        while name:
            made, (tw, th) = layer(text, style, name, px, inner[0])
            if tw <= inner[0] and th <= inner[1]:
                break
            name = NARROWER.get(name)
        if name:
            break
    else:
        raise ValueError(f"needs {tw}x{th}, has {inner[0]}x{inner[1]} at {px} px")
    if turn:
        made = made.rotate(-turn, Image.BICUBIC if turn % 90 else Image.NEAREST, expand=True)
    if "opacity" in style:
        made.putalpha(made.getchannel("A").point(lambda v: round(v * float(style["opacity"]))))
    across, down = style.get("align", "c"), style.get("valign", "m")
    if turn:
        across, down = "c", "m"
    left = x + {"l": pad, "c": (w - made.width) // 2, "r": w - made.width - pad}[across]
    top = y + {"t": pad, "m": (h - made.height) // 2, "b": h - made.height - pad}[down]
    image.alpha_composite(made, (left, top))
    return image, f"{name} {px}"


# ---- rows

def parse(style, names):
    out = {}
    for token in style.split():
        if token.startswith("@"):
            out.update(names[token])
        else:
            key, _, value = token.partition("=")
            if key not in KEYS:
                raise ValueError(f"unknown style key {key}")
            out[key] = value
    return out


def expand(pattern):
    if "*" not in pattern:
        return [pattern]
    base = Path(pattern).parent
    if "*" in str(base):
        found = [p.relative_to(EXTRACT).as_posix() for p in EXTRACT.glob(pattern)]
    else:
        found = [f"{base.as_posix()}/{p.name}" for p in (EXTRACT / base).iterdir()
                 if fnmatch.fnmatch(p.name, Path(pattern).name)]
    if not found:
        raise ValueError(f"no file matches {pattern}")
    return sorted(found)


def rows(group):
    """(line number, file, image, rect text, style dict or text, text)"""
    names = {}
    for n, line in enumerate((GROUPS / f"{group}.tsv").read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) != 5:
            raise ValueError(f"{group}.tsv:{n}: {len(cells)} columns, not 5")
        path, image, rect, style, text = cells
        text = "" if text == "-" else text
        try:
            if path.startswith("@"):
                names[path] = parse(style, names)
                continue
            if rect.startswith("quad "):
                yield from ((n, p, image, rect, style, text) for p in expand(path))
            else:
                style = parse(style, names)
                yield from ((n, p, image, rect, style, text.replace("\\n", "\n")) for p in expand(path))
        except (ValueError, KeyError) as error:
            raise ValueError(f"{group}.tsv:{n}: {error}") from None


def render(group):
    """({(file, image): picture}, {file: {quad: new place}}, problems, [(file, image, rect, how)])"""
    pictures, quads, problems, notes = {}, {}, [], []
    for n, path, image, rect, style, text in rows(group):
        try:
            if rect.startswith("quad "):
                pbi, _, quad = rect[5:].partition(".")
                place = [None] * 8
                for token in style.split():
                    key, _, value = token.partition("=")
                    x, y, w, h = numbers(value)
                    place[{"u": 0, "s": 4}[key]:{"u": 4, "s": 8}[key]] = (x, y, x + w, y + h)
                quads.setdefault(path, {})[(f"{int(pbi):03d}.pbi", int(quad or 0))] = tuple(place)
                continue
            key = path, image
            if key not in pictures:
                pictures[key] = original(path, image).copy()
            box = numbers(rect)
            pictures[key], how = paint(pictures[key], box, style, text)
            notes.append((path, image, box, how))
        except (ValueError, KeyError) as error:
            problems.append(f"{group}.tsv:{n}: {path} {image} {rect} {text!r}: {error}")
    return pictures, quads, problems, notes


def groups():
    return sorted(p.stem for p in GROUPS.glob("*.tsv") if p.stem not in ("movies", "previews"))   # tools/movie.py's


def leftover(path, image, picture, boxes):
    """Original ink that runs out of a cleared rect: strokes of the old text would stay."""
    before = original(path, image).load()
    size, found = picture.size, []

    def inside(x, y):
        return any(bx <= x < bx + bw and by <= y < by + bh for bx, by, bw, bh in boxes)

    def solid(p):
        return p[3] > 96

    for x, y, w, h in boxes:
        edge = [(i, y, i, y - 1) for i in range(x, x + w)] + [(i, y + h - 1, i, y + h) for i in range(x, x + w)]
        edge += [(x, j, x - 1, j) for j in range(y, y + h)] + [(x + w - 1, j, x + w, j) for j in range(y, y + h)]
        crossing = [(a, b) for a, b, c, d in edge if 0 <= c < size[0] and 0 <= d < size[1] and not inside(c, d)
                    and solid(before[a, b]) and solid(before[c, d])]
        if crossing and len(crossing) < 0.5 * len(edge):  # a full edge is a plate under the text, not a stroke
            found.append((x, y, w, h, len(crossing), crossing[0]))
    return found


def made(group):
    """What a group changes: ({(file, image): new texture}, {(file, image): sha1 of the old one}, quads, problems, rects)."""
    pictures, quads, bad, notes = render(group)
    new, old = {}, {}
    for (path, image), picture in pictures.items():
        data = texture(path, image)
        old[path, image] = hashlib.sha1(data).hexdigest()
        new[path, image] = level5.encode(data, picture)
        if ImageChops.difference(picture, original(path, image)).getbbox(alpha_only=False) is None:
            bad.append(f"{group}: {path} {image}: nothing changed")
    for path, changes in quads.items():
        try:
            level5.move(archive(path), changes)
        except (KeyError, IndexError) as error:
            bad.append(f"{group}: {path}: no quad {error}")
    return new, old, quads, bad, len(notes)


def every(names):
    """(group, made(group)) for each group, four at a time; the slowest take 15 s."""
    names = list(names)
    if len(names) == 1:
        return [(names[0], made(names[0]))]
    with ProcessPoolExecutor(4) as pool:
        return list(zip(names, pool.map(made, names)))


def check(names):
    bad, owner = [], {}
    for group, (new, old, quads, problems, rects) in every(names):
        bad += problems
        for (path, image), digest in old.items():
            first = owner.setdefault(digest, (group, new[path, image]))
            if first != (group, new[path, image]):
                bad.append(f"{group}: {path} {image} is a copy of a texture {first[0]} draws differently")
        print(f"{group}: {len(new)} textures, {rects} rects, {sum(map(len, quads.values()))} quads, "
              f"{len(problems)} problems")
    for line in bad:
        print(line)
    return 1 if bad else 0


# ---- build

def copies():
    """{sha1 of a texture: [(file, image)]} for the whole disc, cached beside the extract."""
    cache = ROOT / "work/gfx/copies.json"
    if cache.is_file():
        return json.loads(cache.read_text(encoding="utf-8"))
    found = {}
    for top in ("umd", "mem", "sep"):
        for path in sorted((EXTRACT / top).rglob("*.x[aciv]")):
            data = path.read_bytes()
            name = path.relative_to(EXTRACT).as_posix()
            if data[:4] == b"IMGP":
                members = [("-", data)]
            elif data[:4] == b"XPCK":
                members = [(n[:-3], sub) for n, sub in level5.xpck(data) if sub[:4] == b"IMGP"]
            else:
                continue
            for image, sub in members:
                found.setdefault(hashlib.sha1(sub).hexdigest(), []).append((name, image))
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(found), encoding="utf-8")
    return found


def edits(names=None):
    """{path under work/extract: new bytes} for the build, every copy of a redrawn texture included. The whole set is kept
    in work/gfx, named by the hash of everything it is made from (the extract never changes)."""
    if names:
        return drawn(names)
    digest = hashlib.sha256()
    for path in [*sorted(GROUPS.glob("*.*")), *sorted((ROOT / "fonts").glob("*.ttf")), Path(__file__), Path(level5.__file__)]:
        digest.update(path.name.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    cache = ROOT / f"work/gfx/edits_{digest.hexdigest()[:16]}.zip"
    if not cache.exists():
        out = drawn(groups())
        for old in cache.parent.glob("edits_*.*"):
            old.unlink()
        part = cache.with_suffix(".part")
        with zipfile.ZipFile(part, "w") as z:
            for path, data in out.items():
                z.writestr(path, data)
        part.replace(cache)
    with zipfile.ZipFile(cache) as z:
        return {path: z.read(path) for path in z.namelist()}


def drawn(names):
    where, new, moved = copies(), {}, {}
    for _, (textures, old, quads, problems, _) in every(names):
        if problems:
            raise ValueError("\n".join(problems))
        for key, data in textures.items():
            for other, member in where[old[key]]:
                if new.setdefault(other, {}).setdefault(member, data) != data:
                    raise ValueError(f"{other} {member}: two rows draw copies of this texture differently, one is {key}")
        for path, changes in quads.items():
            moved.setdefault(path, {}).update(changes)
    out = {}
    for path in new.keys() | moved.keys():
        members = new.get(path, {})
        data = members["-"] if "-" in members else level5.repack(
            archive(path), {name + ".xi": sub for name, sub in members.items()})
        out[path] = level5.move(data, moved[path]) if path in moved else data
    return out


# ---- looking

def backdrop(picture, zoom):
    picture = picture.resize((picture.width * zoom, picture.height * zoom), Image.NEAREST)
    back = Image.new("RGBA", picture.size, (88, 96, 112, 255))
    back.alpha_composite(picture)
    return back.convert("RGB")


def draw(names):
    for group in names:
        pictures, _, problems, notes = render(group)
        out = GROUPS / "out" / group
        out.mkdir(parents=True, exist_ok=True)
        for (path, image), picture in pictures.items():
            stem = path.split("psp/")[-1].replace("/", "_").rsplit(".", 1)[0] + "_" + image
            picture.save(out / f"{stem}.png")
            boxes = [box for p, i, box, _ in notes if (p, i) == (path, image)]
            x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
            x1, y1 = max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes)
            area = (max(x0 - 6, 0), max(y0 - 6, 0), min(x1 + 6, picture.width), min(y1 + 6, picture.height))
            zoom = max(1, min(4, 1500 // max(area[2] - area[0], 1), 900 // max(area[3] - area[1], 1)))
            pair = [backdrop(p.crop(area), zoom) for p in (original(path, image), picture)]
            wide = pair[0].width > pair[0].height
            sheet = Image.new("RGB", (pair[0].width if wide else 2 * pair[0].width + 8,
                                      2 * pair[0].height + 8 if wide else pair[0].height), (255, 0, 255))
            sheet.paste(pair[0], (0, 0))
            sheet.paste(pair[1], (0, pair[0].height + 8) if wide else (pair[0].width + 8, 0))
            sheet.save(out / f"{stem}_cmp.png")
            print((out / f"{stem}_cmp.png").relative_to(ROOT).as_posix(), f"zoom {zoom} from {area[0]},{area[1]}")
            for x, y, w, h, count, first in leftover(path, image, picture, boxes):
                print(f"  look: ink crosses the edge of {x},{y},{w},{h} at {count} pixels, first {first}")
        for path, image, box, how in notes:
            print(f"  {path.split('/')[-1]} {image} {','.join(map(str, box))}: {how}")
        for line in problems:
            print(line)


def cells(paths):
    out = ROOT / "work/gfx/cells"
    out.mkdir(parents=True, exist_ok=True)
    for path in paths:
        data = archive(path)
        images = [n[:-3] for n, sub in level5.xpck(data) if sub[:4] == b"IMGP"] if data[:4] == b"XPCK" else ["-"]
        places = level5.sprites(data) if data[:4] == b"XPCK" else []
        print(f"{path}: images {' '.join(sorted(images))}")
        users = {}
        for name, quads in places:
            for i, (u0, v0, u1, v1, x0, y0, x1, y1) in enumerate(quads):
                label = f"u={u0:g},{v0:g},{u1 - u0:g},{v1 - v0:g}"
                users.setdefault(label, []).append((f"{int(name[:3])}.{i}", f"{x0:g},{y0:g},{x1 - x0:g},{y1 - y0:g}"))
        for label, uses in users.items():
            spots = {}
            for quad, spot in uses:
                spots.setdefault(spot, []).append(quad)
            print(f"  {label}\t" + "; ".join(f"s={spot} quad {' '.join(q)}" for spot, q in list(spots.items())[:4])
                  + (f"; {len(spots) - 4} more places" if len(spots) > 4 else ""))
        for image in images:
            picture = backdrop(original(path, image), 3)
            pen = ImageDraw.Draw(picture)
            for name, quads in places:
                for u0, v0, u1, v1, *_ in quads:
                    pen.rectangle((u0 * 3, v0 * 3, u1 * 3 - 1, v1 * 3 - 1), outline=(255, 0, 255))
            stem = path.split("psp/")[-1].replace("/", "_").rsplit(".", 1)[0] + "_" + image
            picture.save(out / f"{stem}.png")
            print(f"  work/gfx/cells/{stem}.png")


def ink(path, image, area=None):
    """Text rows and the runs in them (gaps of 6+ pixels split a run), to find rects without guessing."""
    picture = original(path, image)
    x, y, w, h = numbers(area) if area else (0, 0, *picture.size)
    mask = picture.getchannel("A").crop((x, y, x + w, y + h)).point(lambda v: 255 if v > 40 else 0)
    lines, start = [], None
    for j in range(h + 1):
        full = j < h and mask.crop((0, j, w, j + 1)).getbbox()
        if full and start is None:
            start = j
        elif not full and start is not None:
            lines.append((start, j))
            start = None
    for a, b in lines:
        band = mask.crop((0, a, w, b))
        used = [bool(band.crop((i, 0, i + 1, b - a)).getbbox()) for i in range(w)] + [False] * 6
        runs, at = [], None
        for i, on in enumerate(used):
            if on:
                at = i if at is None else at
                last = i
            elif at is not None and i - last >= 6:
                runs.append((x + at, y + a, last - at + 1, b - a))
                at = None
        for run in runs:
            part = picture.crop((run[0], run[1], run[0] + run[2], run[1] + run[3]))
            tints = sorted(((n, c) for n, c in part.getcolors(1 << 20) if c[3] > 200), reverse=True)[:3]
            print(",".join(map(str, run)), " ".join("%02x%02x%02x" % c[:3] + f"x{n}" for n, c in tints))


def main(args):
    if args[:1] == ["cells"] and args[1:]:
        cells(args[1:])
    elif args[:1] == ["ink"] and len(args) in (3, 4):
        ink(*args[1:])
    elif args[:1] == ["draw"] and args[1:]:
        draw(args[1:])
    elif args[:1] == ["check"]:
        return check(args[1:] or groups())
    else:
        print(__doc__)
        return 0 if args[:1] in ([], ["--help"], ["-h"]) else 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
