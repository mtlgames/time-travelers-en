"""Writes gfx/tipart.tsv. The textures are opaque, so the old lettering is filled over with stacks of small rects
(colours diffused in from around it) and the English is set with clear=none, turned with rot=ANGLE where needed."""
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import numpy as np
import gfx

FILLS, TEXTS = [], []
MASKS = {}
# the picture inside each texture, in px; 424-wide pictures carry a frame line at the sides that must stay
SHOWN = {'0310': (2, 2, 422, 236), '1010': (0, 2, 424, 238), '1310': (2, 0, 422, 238)}


def tip(number, ext='xa'):
    return f'mem/psp/tip/tip{number}.{ext}'


def row(out, path, rect, style, text='-'):
    out.append('\t'.join((path, '000', ','.join(str(int(v)) for v in rect), style, text)))


def label(path, rect, style, text):
    row(TEXTS, path, rect, f'{style} clear=none', text)


def pixels(path):
    return np.array(gfx.original(path, '000').convert('RGB')).astype(float)


def grow(mask, n):
    for _ in range(n):
        m = mask.copy()
        m[1:] |= mask[:-1]
        m[:-1] |= mask[1:]
        m[:, 1:] |= mask[:, :-1]
        m[:, :-1] |= mask[:, 1:]
        mask = m
    return mask


def shown(path):
    high, wide = pixels(path).shape[:2]
    x0, y0, x1, y1 = SHOWN.get(path[-7:-3], (0, 0, wide, high))
    out = np.zeros((high, wide), bool)
    out[y0:y1, x0:x1] = True
    return out


def bar(path, p0, p1, half):
    high, wide = pixels(path).shape[:2]
    ys, xs = np.mgrid[0:high, 0:wide]
    (ax, ay), (bx, by) = p0, p1
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    along, across = (xs - ax) * ux + (ys - ay) * uy, -(xs - ax) * uy + (ys - ay) * ux
    return (along >= 0) & (along <= length) & (np.abs(across) <= half) & shown(path)


def emit(path, mask, colours, step=8):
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
            row(FILLS, path, (x0, top, x1 - x0, y - top), f'font=sans-b size=8 clear=fill:{key}')
        open_ = now


def erase(path, p0, p1, half, which=None, spread=0):
    """Repaint the bar, or only the letters `which` picks in it, from the colours around."""
    area = bar(path, p0, p1, half)
    if which:
        area = grow(which(pixels(path)) & area, spread) & area
    MASKS.setdefault(path, np.zeros(area.shape, bool))[:] |= area


def box(path, x, y, w, h, which=None, spread=0):
    erase(path, (x, y + (h - 1) / 2), (x + w - 1, y + (h - 1) / 2), (h - 1) / 2, which, spread)


def plate(path, p0, p1, half, tint):
    """A strip of one colour, filled over whole."""
    emit(path, bar(path, p0, p1, half), np.full(pixels(path).shape, tint, float), step=1)


def diffuse(colours, mask, rounds=90):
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
    for _ in range(30):
        mean = sum(np.roll(cur, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))) / 4
        cur[mask] = mean[mask]
    return cur


def slant(path, centre, wide, high, angle, style, text):
    cx, cy = centre
    turn = f' rot={angle}' if angle else ''
    label(path, (round(cx - wide / 2), round(cy - high / 2), wide, high), f'{style}{turn}', text)


bright = lambda level: lambda c: c.mean(2) > level
dark = lambda level: lambda c: c.mean(2) < level


# ---- TIP031: magazine spread
P = tip('0310')
INK = lambda c: (c.mean(2) > 165) | (c.mean(2) < 45)
for p0, p1, half in (((6, 37), (136, 40), 11), ((2, 62), (178, 72), 19), ((8, 100), (306, 118), 21),
                     ((2, 133), (423, 157), 23)):
    erase(P, p0, p1, half, INK, 3)
BIG = 'font=sans-x fill=ece4e6 stroke=2:101010'
slant(P, (71, 38), 134, 24, 2, f'{BIG} size=17 min=13', 'EXCLUSIVE SCOOP!')
slant(P, (90, 66), 180, 38, 3, f'{BIG} size=29 min=20', '4/28 SHIBUYA')
slant(P, (156, 108), 296, 42, 3, f'{BIG} size=31 min=20', 'VIRUS TERROR ATTACK:')
slant(P, (213, 146), 420, 52, 3, f'{BIG} size=31 min=20', 'THE CHILLING TRUTH REVEALED')

# ---- TIP044: particle accelerator
P = tip('0410')
BLUE = 'font=sans-b size=15 min=11 fill=8ccce8'
for erased, rect, text in (((12, 4, 68, 21), (12, 5, 82, 20), 'Detector'),
                           ((214, 30, 90, 20), (214, 31, 130, 20), 'Accelerating Cavity'),
                           ((262, 94, 90, 20), (262, 94, 104, 20), 'Positron Source')):
    box(P, *erased, bright(75), 2)
    label(P, rect, BLUE, text)

# ---- TIP081: time line
P = tip('0640')
for y, fill, text in ((5, 'c8c4ec', 'Future'), (62, 'ffffff', 'Present'), (186, 'f4dca0', 'Past')):
    box(P, 272, y, 44, 20)
    label(P, (263, y, 62, 20), f'font=serif-b size=16 min=11 fill={fill}', text)

# ---- TIP082: light cone
P = tip('0650')
SPOTS = (((193, 7, 36, 16), '30a070', 'Future'), ((225, 32, 72, 18), '3060e0', 'Light Cone'),
         ((34, 51, 100, 18), '3060e0', 'Timelike Region'), ((283, 102, 102, 15), '3060e0', 'Spacelike Region'),
         ((28, 122, 100, 17), '3060e0', 'Spacelike Region'), ((299, 161, 94, 18), '3060e0', 'Timelike Region'),
         ((122, 189, 70, 18), '3060e0', 'Light Cone'), ((193, 214, 36, 17), '8040c0', 'Past'))
for rect, glow, text in SPOTS:
    box(P, *rect, bright(130), 2 if 'Spacelike' not in text else 1)
    x, y, w, h = rect
    label(P, (x - 4, y + h // 2 - 14, w + 8, 28),f'font=sans-b size=13 min=10 fill=ffffff glow=3:{glow}', text)
box(P, 193, 110, 36, 18, lambda c: (c.mean(2) > 190) | ((c[..., 0] > c[..., 2] + 20) & (c.mean(2) < 170)), 2)
label(P, (186, 109, 50, 20), 'font=sans-b size=13 min=10 fill=ffffff stroke=2:704010', 'Present')

# ---- TIP084: the eating and singing show, letters standing round the ring
P = tip('1010')
CX, CY, RADIUS = 209.5, 133, 165
colours = pixels(P)
ys, xs = np.mgrid[0:colours.shape[0], 0:colours.shape[1]]
radius = np.hypot(xs + 0.5 - CX, ys + 0.5 - CY)
disc = (radius >= 124) & (radius <= 205) & shown(P)
red_or_white = (colours[..., 0] > colours[..., 1] + 25) | (colours.min(2) > 130)
letters = grow(red_or_white & (radius >= 130) & (radius <= 204.5) &((xs < 118) | (xs > 300)), 3) & disc
behind = colours.copy()
ring = np.round(radius).astype(int)
for r in np.unique(ring[letters]):
    clean = (ring == r) & disc & ~grow(letters, 1) & (colours[..., 1] > colours[..., 0])
    if clean.sum() > 3:
        behind[letters & (ring == r)] = np.median(colours[clean], axis=0)
emit(P, letters, behind, step=6)


def arc_text(path, text, middle, size):
    face = gfx.font('impact', size)
    widths = [face.getlength(c) + 4.5 for c in text]
    at = middle - math.degrees(sum(widths) / RADIUS) / 2
    for letter, width in zip(text, widths):
        a = at + math.degrees(width / 2 / RADIUS)
        at += math.degrees(width / RADIUS)
        if letter == ' ':
            continue
        x, y = CX + RADIUS * math.cos(math.radians(a)), CY + RADIUS * math.sin(math.radians(a))
        turn = (round(a + 90) + 180) % 360 - 180
        slant(path, (x, y), size + 8, round(size * 1.5), turn,
              f'font=impact size={size} min={size} fill=b02428 stroke=2:ffffff', letter)


arc_text(P, "BIG EATERS'", 180, 30)
arc_text(P, 'SONG BATTLE', 0, 30)

# ---- TIP172: laser interferometer
P = tip('1190')
for erased, rect, style, text in (
        ((163, 9, 62, 22), (163, 9, 66, 22), 'align=l', 'Mirror'),
        ((201, 62, 182, 22), (199, 60, 186, 24), 'align=l', 'Splits the light in two'),
        ((10, 90, 102, 46), (8, 90, 108, 48), '', 'Laser\\nEmitter'),
        ((342, 128, 62, 20), (340, 126, 68, 22), '', 'Mirror'),
        ((254, 205, 64, 22), (252, 204, 84, 24), 'align=l', 'Detector')):
    box(P, *erased, dark(110), 2)
    label(P, rect, f'font=sans-b size=18 min=12 fill=101010 {style}', text)

# ---- TIP116: idol magazine (256x256, very small print)
P = tip('1240', 'xc')


def mag(rect, which, style, text, spread=1):
    box(P, *rect, which, spread)
    label(P, rect, style, text)


light = bright(170)
pink = lambda c: (c[..., 0] > 170) & (c[..., 1] < 150)
mag((6, 3, 74, 10), lambda c: (c[..., 0] > 200) & (c[..., 2] < 140), 'font=cond-b size=9 min=6 fill=fff060 stroke=1:c06000',
    'Idol SEXY Bikini Special')
mag((77, 7, 34, 26), pink, 'font=cond-b size=9 min=6 fill=f020a0 stroke=1:ffffff', 'Life-Size\\nPoster\\nFree Pair')
mag((4, 45, 34, 30), light, 'font=sans-x size=10 min=7 fill=ffffe0 stroke=1:c89000', 'Atsumi')
mag((8, 79, 20, 13), bright(190), 'font=cond-b size=6 min=5 fill=ffffff', 'First\\ntime!')
mag((3, 92, 42, 33), light, 'font=sans-x size=10 min=7 fill=ffffe0 stroke=1:c89000', 'Maekawa')
mag((92, 55, 30, 31), light, 'font=cond-b size=7 min=5 fill=fffff0 stroke=1:c89000',
    'Pea Kumano\\nAsako Kotori\\nSatomi Oike\\nNao Tezuka')
mag((90, 94, 32, 9), light, 'font=cond-b size=7 min=5 fill=fffff0 stroke=1:c89000', 'Misato Ishihara')
mag((64, 108, 59, 17), lambda c: (c.mean(2) > 195) | ((c[..., 0] > 200) & (c[..., 1] < 160)),
    'font=cond-b size=8 min=5 fill=f07010 stroke=1:ffffff', 'Those Ad Beauties,\\nAll Together!')
box(P, 124, 14, 7, 32)
label(P, (123, 12, 9, 36), 'font=cond-b size=7 min=5 fill=201818 rot=90', 'POM!')
mag((141, 8, 92, 10), dark(200), 'font=cond-b size=8 min=6 fill=604838', 'Only at Five Leven.')
mag((160, 21, 56, 19), pink, 'font=cond-b size=8 min=6 fill=f02878', 'New: Budget\\nSweets!')
red = lambda c: (c[..., 0] > 170) & (c[..., 1] < 160)
box(P, 134, 133, 103, 27, red, 1)
label(P, (154, 133, 58, 11), 'font=sans-x size=8 min=6 fill=e81810 stroke=1:ffffff', 'Idol')
label(P, (134, 143, 103, 17), 'font=sans-x size=12 min=8 fill=e81810 stroke=1:ffffff', 'Advice Corner')
for x, top, high, text in ((98, 134, 56, 'Dream college,\\nyet unfulfilled.'),
                           (222, 163, 60, 'My allowance\\nis not enough.')):
    box(P, x, top, 15, high, red, 1)
    label(P, (x, top, 15, high), 'font=cond-b size=7 min=5 fill=e02810 rot=90', text)

# ---- TIP121: official goods
P = tip('1310')
goods = lambda c: ((c.min(2) > 215) | ((c[..., 2] > c[..., 1] + 25) & (c[..., 0] < 190))
                   | (c[..., 1] > c[..., 0] + 10))
for p0, p1, half in (((48, 87), (380, 83), 27), ((14, 154), (412, 147), 31)):
    erase(P, p0, p1, half, goods, 3)
GOODS = 'font=sans-x fill=ffffff stroke=2:802080 glow=5:58d048'
slant(P, (214, 85), 340, 58, 0, f'{GOODS} size=29 min=18', "O-Kyan Girls' Academy")
slant(P, (213, 151), 390, 60, 0, f'{GOODS} size=33 min=20', 'Official Goods')

# ---- TIP177: the collider under the border
P = tip('1760')
SKY = 'font=sans-b size=13 min=10 fill=181810'
for erased, rect, text in (((207, 22, 88, 18), (206, 20, 94, 20), 'ATLAS Detector'),
                           ((91, 35, 92, 18), (86, 33, 100, 20), 'LHC-b Detector'),
                           ((311, 35, 76, 18), (306, 33, 88, 20), 'ALICE Detector'),
                           ((49, 58, 70, 18), (44, 56, 80, 20), 'CMS Detector')):
    box(P, *erased, dark(95), 2)
    label(P, rect, SKY, text)
for erased, rect, text in (((8, 121, 66, 18), (6, 120, 68, 20), '100 m Deep'),
                           ((323, 206, 68, 18), (322, 205, 72, 20), '27 km Around')):
    box(P, *erased, bright(140), 2)
    label(P, rect, 'font=sans-b size=13 min=9 fill=fff8e8', text)

# ---- TIP210: women's weekly (144x256, tilted cover)
P = tip('2060')
WHITE, BLACK = (250, 248, 248), (16, 6, 10)
CYAN, PURPLE, PINKY = (88, 180, 224), (122, 62, 156), (170, 80, 156)


def strip(p0, p1, half, tint, style, text, angle, wide, high, centre=None):
    plate(P, p0, p1, half, tint)
    at = centre or ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    slant(P, at, wide, high, angle, style, text)


strip((0, 17), (143, 6), 7, CYAN, 'font=cond-b size=10 min=7 fill=101828', 'Tama Tells All: Hell at Home', -5,
      138, 13)
strip((46, 27), (143, 18), 5, WHITE, 'font=cond-b size=8 min=6 fill=b03880', "Infertile? Blame His Nights Out",
      -5, 96, 10)
plate(P, (13, 37), (46, 33), 7, WHITE)
plate(P, (14, 47), (91, 37), 8, PURPLE)
plate(P, (91, 36), (143, 30), 9, PURPLE)
slant(P, (52, 42), 74, 16, -7, 'font=sans-b size=12 min=9 fill=ffffff', 'Hulk Suzumiya')
slant(P, (117, 31), 52, 18, -6, 'font=cond-b size=7 min=5 fill=ffffff', 'Grappler Kawai\\nBreaks It Off')
strip((92, 50), (143, 44), 5, BLACK, 'font=cond-b size=7 min=5 fill=ffffff', '"Your breath stinks"', -6, 54, 10)
plate(P, (0, 68), (135, 53), 15, BLACK)
plate(P, (6, 30), (6, 78), 7, WHITE)
label(P, (0, 31, 13, 46), 'font=cond-b size=10 min=7 fill=a848a0 rot=90', 'WEEKLY')
slant(P, (74, 61), 118, 24, -6, 'font=sans-x size=16 min=11 fill=b860ac', 'Women of Rumor')
strip((17, 86), (92, 79), 7, BLACK, 'font=cond-b size=10 min=7 fill=ffffff', '128% success rate!', -5, 76, 13)
erase(P, (20, 103), (103, 92), 7, lambda c: c.min(2) > 150, 2)
erase(P, (23, 119), (100, 109), 7, lambda c: c.min(2) > 150, 2)
TIPS = 'font=cond-b size=9 min=6 fill=ffffff stroke=1:201418'
slant(P, (61, 98), 84, 12, -7, TIPS, 'Living-Mummy Diet:')
slant(P, (61, 113), 80, 12, -7, TIPS, 'No Rebound, Ever')
box(P, 0, 96, 21, 87, dark(115), 2)
label(P, (1, 94, 18, 91), 'font=xcond-b size=13 min=9 fill=100808 rot=90', 'Consumption Tax')
box(P, 5, 180, 18, 70, dark(140), 1)
label(P, (6, 186, 16, 66), 'font=cond-b size=8 min=6 fill=281828 rot=90', 'Not One Yen!')
erase(P, (32, 129), (49, 213), 12, lambda c: (c[..., 2] < 150) & (c[..., 0] > 170), 2)
slant(P, (43, 171), 84, 26, 0, 'font=cond-b size=9 min=6 fill=f8f060 stroke=1:506090 rot=80',
      'Criminally Tasty!\\nKusaya Recipes')
YELLOW = (246, 236, 92)
plate(P, (26, 228), (88, 208), 8, YELLOW)
plate(P, (32, 244), (124, 214), 8, YELLOW)
slant(P, (57, 219), 70, 13, -17, 'font=cond-b size=10 min=7 fill=201808', 'Peach-Butt Workout')
slant(P, (78, 230), 100, 13, -18, 'font=cond-b size=10 min=7 fill=201808', 'Cured My Liver Cancer!')
erase(P, (86, 242), (141, 233), 7, lambda c: (c[..., 2] > c[..., 1] + 25) & (c[..., 0] < 190), 2)
slant(P, (114, 238), 54, 13, -9, 'font=cond-b size=9 min=6 fill=7030a0', 'Tax-Saving...')

# ---- TIP233: the wrapper of an Umee-bo
P = tip('1990')
logo = lambda c: ((c[..., 0] > 180) & (c[..., 1] > c[..., 2] + 45)) | (c.max(-1) < 95) | (c.min(-1) > 165)
erase(P, (121, 135), (172, 107), 16, logo, 2)
erase(P, (134, 145), (185, 128), 15, logo, 2)
erase(P, (151, 171), (201, 147), 14, logo, 2)
wrapper = bar(P, (114, 159), (208, 122), 37)
letters = MASKS.pop(P) & wrapper
colours = pixels(P)  # the logo reaches the edges of the wrapper: only its red may flow in, not the paper around it
red = (colours[..., 0] > 140) & (colours[..., 1] < colours[..., 0] - 70) & (colours[..., 2] < colours[..., 1] + 30)
emit(P, letters, diffuse(colours, ~(red & wrapper & ~letters)))
slant(P, (159, 139), 84, 40, -22, 'font=sans-x size=30 min=20 fill=f8b848:f09020 stroke=2:201410 glow=2:ffffff', 'Umee')
erase(P, (117, 174), (149, 174), 12, lambda c: c[..., 2] > c[..., 0] + 40, 2)
slant(P, (133, 174), 34, 24, -22, 'font=sans-x size=20 min=12 fill=1868b0 stroke=1:101820', 'Bo')
erase(P, (84, 148), (102, 189), 6, lambda c: (c[..., 0] > 190) & (c[..., 1] < 215) & (c[..., 2] < 215) & (c[..., 1] < c[..., 2] + 40), 1)
slant(P, (93, 169), 42, 12, 67, 'font=cond-b size=11 min=7 fill=e03028', 'Mentai')

# ---- TIP305: annihilation
P = tip('2930')
for erased, rect, style, text in (((6, 55, 54, 21), (6, 53, 66, 22), 'align=l', 'Particle'),
                                  ((301, 55, 80, 21), (282, 53, 98, 22), 'align=r', 'Antiparticle')):
    box(P, *erased, bright(80), 3)
    label(P, rect, f'font=sans-b size=16 min=11 fill=ffffff {style}', text)
box(P, 180, 89, 24, 23, dark(235), 2)
label(P, (170, 91, 44, 19), 'font=sans-b size=13 min=10 fill=ffffff stroke=2:707880', 'Light')

# ---- TIP311: rotating black hole
P = tip('3000')
white_ink = lambda c: (c[..., 1] > 75) & (c[..., 2] > 75)
box(P, 148, 51, 122, 34, white_ink, 3)
slant(P, (209, 72), 140, 20, 0, 'font=serif-b size=16 min=11 fill=ffffff shadow=1,1:000000', 'Event Horizon')
box(P, 30, 88, 86, 31, bright(110), 2)
slant(P, (76, 108), 100, 20, 0, 'font=serif-b size=16 min=11 fill=ffffff', 'Ergosphere')

for path, mask in MASKS.items():
    if mask.any():
        source = pixels(path)
        inside = shown(path)
        x0, y0, x1, y1 = SHOWN.get(path[-7:-3], (0, 0, source.shape[1], source.shape[0]))
        source[~inside] = source[np.clip(np.nonzero(~inside)[0], y0, y1 - 1), np.clip(np.nonzero(~inside)[1], x0, x1 - 1)]
        emit(path, mask, diffuse(source, mask), step=8)

head = ['# written by tools/gfxgen/tipart.py:change it there and run it again']
(ROOT / 'gfx/tipart.tsv').write_text('\n'.join(head + FILLS + TEXTS) + '\n', encoding='utf-8', newline='\n')
print(len(FILLS), 'fills', len(TEXTS), 'texts')
