"""Writes gfx/storyart.tsv. Slanted and curved lettering needs what one rect can't say: the old text is filled over
with stacks of small rects (the colours diffused in from around it), and the English is set with rot=ANGLE."""
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import numpy as np
import gfx
import m07

FILLS, TEXTS = [], []
MASKS = {}  # (path, image) -> mask of the pixels to repaint from their surroundings


def row(out, path, image, rect, style, text='-'):
    out.append('\t'.join((path, image, ','.join(str(int(v)) for v in rect), style, text)))


def mask_of(path, image):
    if (path, image) not in MASKS:
        size = gfx.original(path, image).size
        MASKS[path, image] = np.zeros(size[::-1], bool)
    return MASKS[path, image]


def pixels(path, image):
    return np.array(gfx.original(path, image).convert('RGB')).astype(float)


def grow(mask, n):
    for _ in range(n):
        m = mask.copy()
        m[1:] |= mask[:-1]
        m[:-1] |= mask[1:]
        m[:, 1:] |= mask[:, :-1]
        m[:, :-1] |= mask[:, 1:]
        mask = m
    return mask


def bar(path, image, p0, p1, half):
    """Mask of the slanted bar from p0 to p1, `half` px to each side of that line."""
    high, wide = mask_of(path, image).shape
    ys, xs = np.mgrid[0:high, 0:wide]
    (ax, ay), (bx, by) = p0, p1
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    along, across = (xs - ax) * ux + (ys - ay) * uy, -(xs - ax) * uy + (ys - ay) * ux
    seen = 512 if '6000_c10' in path else 272  # below that the texture is never shown
    return (along >= 0) & (along <= length) & (np.abs(across) <= half) & (xs < 480) & (ys < seen)


def erase(path, image, p0, p1, half, which=None, spread=0):
    """Repaint the bar, or only the pixels in it that `which(rgb)` picks (the letters) plus `spread` px around them."""
    area = bar(path, image, p0, p1, half)
    if which:
        area = grow(which(pixels(path, image)) & area, spread) & area
    mask_of(path, image)[:] |= area


def paper(path, image, p0, p1, half, keep):
    """Repaint a bar that lies on a smooth band: at each step along it, the colour of the pixels there that `keep`
    accepts (the background, not the letters), smoothed along the bar."""
    colours = pixels(path, image)
    area = bar(path, image, p0, p1, half)
    (ax, ay), (bx, by) = p0, p1
    length = math.hypot(bx - ax, by - ay)
    ys, xs = np.nonzero(area)
    along = np.round((xs - ax) * (bx - ax) / length + (ys - ay) * (by - ay) / length).astype(int)
    back = keep(colours)[ys, xs]
    steps = int(along.max()) + 1
    found = np.full((steps, 3), np.nan)
    for t in range(steps):
        near = back & (np.abs(along - t) <= 4)
        if near.sum() > 5:
            found[t] = np.median(colours[ys[near], xs[near]], axis=0)
    known = np.flatnonzero(~np.isnan(found[:, 0]))
    found = np.stack([np.interp(np.arange(steps), known, found[known, c]) for c in range(3)], 1)
    kernel = np.ones(21) / 21
    found = np.stack([np.convolve(np.pad(found[:, c], 10, mode='edge'), kernel, 'valid') for c in range(3)], 1)
    out = colours.copy()
    out[ys, xs] = found[along]
    emit(path, image, area, out, step=4)


def emit(path, image, mask, colours, step=6):
    """Rows of equal (quantised) colour, equal runs on neighbouring rows joined into one rect."""
    q = np.clip(np.round(colours / step) * step, 0, 255).astype(int)
    open_ = {}
    for y in range(mask.shape[0] + 1):
        now = {}
        if y < mask.shape[0]:
            at = None
            for x in np.flatnonzero(mask[y]):
                key = '%02x%02x%02x' % tuple(q[y, x])
                if at and x == at[1] and key == at[2]:
                    at[1] += 1
                else:
                    if at:
                        now[tuple(at)] = None
                    at = [int(x), int(x) + 1, key]
            if at:
                now[tuple(at)] = None
        for run in now:
            now[run] = open_.pop(run, y)
        for (x0, x1, key), top in open_.items():
            row(FILLS, path, image, (x0, top, x1 - x0, y - top), f'font=sans-b size=8 clear=fill:{key}')
        open_ = now


def diffuse(colours, mask, rounds=80):
    known, cur = ~mask, colours.copy()
    cur[mask] = 0
    for _ in range(rounds):
        total, acc = np.zeros(mask.shape), np.zeros(colours.shape)
        for shift, axis in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            k, v = np.roll(known, shift, axis), np.roll(cur, shift, axis)
            total += k
            acc += v * k[..., None]
        new = mask & ~known & (total > 0)
        cur[new] = acc[new] / total[new][:, None]
        known = known | new
    for _ in range(30):  # smooth the seams of the four fronts
        mean = sum(np.roll(cur, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))) / 4
        cur[mask] = mean[mask]
    return cur


def slant(path, image, centre, wide, high, angle, style, text):
    cx, cy = centre
    turn = f' rot={angle}' if angle else ''
    row(TEXTS, path, image, (round(cx - wide / 2), round(cy - high / 2), wide, high), f'{style}{turn} clear=none', text)


def plate(path, image, p0, p1, half, tint):
    emit(path, image, bar(path, image, p0, p1, half), np.full(pixels(path, image).shape, tint, float), step=1)


# ---- C01: newspaper, the headlines run off to the upper right
P = 'sep/C01/psp/telop/C01A_1122_c2.xa'
paper(P, '000', (6, 48), (297, 8), 19, lambda c: c.mean(2) < 45)
paper(P, '000', (22, 132), (494, 43), 22,lambda c: c.mean(2) > 195)
paper(P, '000', (262, 246), (479, 136), 10, lambda c: c.mean(2) < 60)
slant(P, '000', (146, 31), 270, 36, -8, 'font=sans-x size=30 min=20 fill=e8f4f8 glow=1:e8f4f880', 'NAGATACHO REELS!')
slant(P, '000', (251, 88), 430, 44, -11, 'font=sans-x size=32 min=22 fill=14141c glow=1:14141c80',
      'MINISTER KITAHARA SLAIN')
slant(P, '000', (370, 191), 224, 24, -27, 'font=sans-b size=15 min=11 fill=eef0f4', 'Vice-Minister Tomizuka Shot Dead')

# ---- C01: sale stamp, the lettering follows the ring
P = 'sep/C01/psp/telop/C01A_1122_c5.xa'
CX, CY, RADIUS = 240.7, 137.3, 107.5


def arc_clear(image):
    """The background is round, centred like the stamp: a letter pixel takes the colour found at its own radius."""
    colours = pixels(P, image)
    ys, xs = np.mgrid[0:colours.shape[0], 0:colours.shape[1]]
    radius = np.hypot(xs + 0.5 - CX, ys + 0.5 - CY)
    band = (radius >= 95.7) &(radius <= 116.5) & (xs < 480) & (ys < 272)
    letters = grow(band & (colours[..., 0] > 90), 3) & band
    out = colours.copy()
    ring = np.round(radius).astype(int)
    for r in np.unique(ring[letters]):
        clean = (ring == r) & band & ~grow(letters, 1)
        out[letters & (ring == r)] = np.median(colours[clean], axis=0)
    emit(P, image, letters, out, step=2)


def arc_text(image, text, middle, size, fill, top):
    """One letter per rect, turned to stand on the ring. top: reads clockwise over the top, else under the bottom."""
    face = gfx.font('sans-b', size)
    widths = [face.getlength(c) + 1 for c in text]
    step = 1 if top else -1
    at = middle - step * math.degrees(sum(widths) / RADIUS) / 2
    for letter, width in zip(text, widths):
        a = at + step * math.degrees(width / 2 / RADIUS)
        at += step * math.degrees(width / RADIUS)
        if letter == ' ':
            continue
        x, y = CX + RADIUS * math.cos(math.radians(a)), CY + RADIUS * math.sin(math.radians(a))
        turn = round(a + 90 if top else a - 90)
        turn = (turn + 180) % 360 - 180
        slant(P, image, (x, y), size + 6, round(size * 1.4), turn, f'font=sans-b size={size} min={size} fill={fill}',
              letter)


for image, fill in (('000', 'ea1c24'), ('001', 'c81a22')):
    arc_clear(image)
    arc_text(image, 'SALE ALERT!', 270, 17, fill, True)
    arc_text(image, 'GW: ALL SPRING WEAR MARKED DOWN', 93, 14, fill, False)

# ---- H03: university home page
P = 'sep/H03/psp/telop/h03a_1120_c5.xa'


def block(rect, which=None, spread=0):
    x, y, w, h = rect
    erase(P, '000', (x, y + (h - 1) / 2), (x + w - 1, y + (h - 1) / 2), (h - 1) / 2, which, spread)


block((86, 56, 172, 34), lambda c: c.mean(2) < 170, 2)
slant(P, '000', (170, 73), 176, 32, 0, 'font=serif-b size=25 min=13 fill=1c4650', 'TEITO UNIVERSITY')
block((26, 46, 42, 19), lambda c: c.mean(2) > 170, 1)
slant(P, '000', (46, 55), 42, 17, 0, 'font=serif-b size=12 min=10 fill=f4fafc', 'TU')
for x, w in ((5, 138), (155, 142), (314, 152)):
    block((x, 142, w, 21), lambda c: c.mean(2) < 170, 2)
for x, w in ((13, 112), (138, 113), (262, 160), (433, 47)):
    block((x, 176, w, 21), lambda c: c.mean(2) < 165, 2)
NAV = 'font=sans-s size=15 min=11 fill=10505c'
for centre, wide, text in (((74, 152), 138, 'About Teito'), ((226, 152), 142, 'Research Centers'),
                           ((390, 152), 152, 'Admissions'), ((69, 187), 112, 'Alumni'),
                           ((194, 187), 113, 'International Students'), ((342, 187), 160, 'General Public'),
                           ((456, 187), 46, 'Business')):
    slant(P, '000', centre, wide, 21, 0, NAV, text)
block((4, 226, 63, 57))
slant(P, '000', (35, 248), 64, 40, 0, 'font=serif-b size=18 min=13 fill=f4eef8', 'Papers')

m07.draw(erase, plate, slant)

# ---- R03: hero title card. Black letters over rays: each cleared pixel takes the colour further along its ray
P = 'sep/R03/psp/telop/r03a_2510.xa'
colours = pixels(P, '000')
RAY = (137, 172)
ORANGE, YELLOW = (255, 170, 98), (255, 255, 98)
letters = np.zeros(colours.shape[:2], bool)
for x0, y0, x1, y1 in ((28, 52, 265, 115), (178, 128, 288, 186)):
    letters[y0:y1, x0:x1] = colours[y0:y1, x0:x1, 0] < 225
letters = grow(letters, 2)
behind = colours.copy()
for y, x in zip(*np.nonzero(letters)):
    dx, dy = x - RAY[0], y - RAY[1]
    d = math.hypot(dx, dy) or 1
    found = ORANGE
    for way in (1, -1):
        for n in range(1, 260):
            qx, qy = round(x + way * n * dx / d), round(y + way * n * dy / d)
            if not (0 <= qx < 480 and 0 <= qy < 272):
                break
            r, g = colours[qy, qx, 0], colours[qy, qx, 1]
            if not letters[qy, qx] and r > 245 and g > 150:
                found = YELLOW if g > 212 else ORANGE
                break
        else:
            continue
        if not (0 <= qx < 480 and 0 <= qy < 272):
            continue
        break
    behind[y, x] = found
emit(P, '000', letters, behind, step=1)
slant(P, '000', (146, 85), 236, 66, 0, 'font=impact size=52 min=36 fill=000000 skew=0.22', 'RESSENTI')
slant(P, '000', (232, 157), 104, 62, 0, 'font=impact size=50 min=34 fill=000000 skew=0.22', 'MAN')

# ---- R03: Inuyama's card. Letters over roses and a suit can't be erased, so each Japanese line gets a ribbon
P = 'sep/R03/psp/telop/r03b_0400_c8.xa'
# the English name is already printed under the Japanese one, so that only goes; the tagline keeps its look
erase(P, '000', (0, 68), (190, 161), 33,
      lambda c: ((c[..., 2] - c[..., 0] > 55) & (c[..., 2] > 90)) | (c.mean(2) < 55), 3)
erase(P, '000', (312, 196), (479, 253), 18)
erase(P, '000', (306, 229), (434, 271), 22)
GLOW = 'font=serif-b size=14 min=11 fill=101820 stroke=2:d8faff'
slant(P, '000', (390, 224), 180, 28, 17, GLOW, '\u2014\u2014 I long to be the star')
slant(P, '000', (383, 247), 170, 28, 17, GLOW, 'that shines in your eyes')

def coarse(colours, mask, wide=3):
    """One colour per stretch of `wide` px of a row: the background is smooth, and the TSV stays small."""
    out = colours.copy()
    for y in range(mask.shape[0]):
        xs = np.flatnonzero(mask[y])
        for k in np.unique(xs // wide):
            part = xs[xs // wide == k]
            out[y, part] = np.median(colours[y, part], axis=0)
    return out


for (path, image), mask in MASKS.items():
    if mask.any():
        wide = 1 if 'r03b' in path else 3
        emit(path, image, mask, coarse(diffuse(pixels(path, image), mask), mask, wide), step=8)

head = ['# written by tools/gfxgen/storyart.py:change it there and run it again']
(ROOT / 'gfx/storyart.tsv').write_text('\n'.join(head + FILLS + TEXTS) + '\n', encoding='utf-8', newline='\n')
print(len(FILLS), 'fills', len(TEXTS), 'texts')
