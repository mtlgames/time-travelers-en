"""The five preview movies (yokoku_chapter02-06): red and black words typed over photo cards, in English.

    python -X utf8 tools/tilt.py calibrate          follow every card through the movies -> gfx/tilt.json
    python -X utf8 tools/tilt.py cards MOVIE OUT.png   the found letters, the cleaned card and the English card

All five movies run the same 15 card moves: a card comes in every 32 frames, its words are typed, the colour drains, the
card drops onto the table. gfx/tilt.json holds, per card and frame, the homography from the card's reference frame (all
words typed, still full size), found from the matches of all five movies together. gfx/previews.tsv has the words: movie,
card, text (*red*, \\n = second line). movie.py draws them through Preview."""
import functools
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import gfx

ROOT = Path(__file__).resolve().parents[1]
WORDS, MOVES = ROOT / "gfx/previews.tsv", ROOT / "gfx/tilt.json"
NAMES = [f"yokoku_chapter{n:02}" for n in range(2, 7)]
CARDS = 15
W, H = 480, 272
ANGLE = [13, 12, -10, 14, 12, -13, 13, -11, 14, -14, 13, -12, 14, -14, -10]  # degrees the baseline rises
BEFORE, AFTER = 26, 30          # frames followed around the reference frame
RED, BLACK = (184, 10, 38), (8, 8, 10)
ROOM = (412, 132)               # the text block, along the baseline and across it


def reference(card):
    return 108 + 32 * card - (7 if card == CARDS - 1 else 0)    # the last card is under a flash from frame 550


def words():
    out = {}
    for n, line in enumerate(WORDS.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip() and not line.startswith("#"):
            cells = line.split("\t")
            if len(cells) != 3:
                raise ValueError(f"previews.tsv:{n}: {len(cells)} columns, not 3")
            out.setdefault(cells[0], {})[int(cells[1])] = cells[2].replace("\\n", "\n")
    return out


# ---- the Japanese

def disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def red(p):
    return (p[..., 0].astype(int) - p[..., 1] > 60) & (p[..., 0] > 90)


def strokes(p, card):
    """(labels, count, [is red]) of the letter parts on the reference frame p: red ones, and black ones in a white glow
    near the card's baseline."""
    rise = math.tan(math.radians(ANGLE[card]))
    grey = cv2.cvtColor(p, cv2.COLOR_RGB2GRAY)
    r = cv2.morphologyEx(red(p).astype(np.uint8), cv2.MORPH_CLOSE, disc(1))
    labels, kinds = np.zeros((H, W), np.int32), [None]
    count, found, stats, _ = cv2.connectedComponentsWithStats(r)
    for i in range(1, count):
        if stats[i, 4] >= 25:
            labels[found == i] = len(kinds)
            kinds.append(True)
    near_red = cv2.dilate(r, disc(1))
    for level in (78, 62, 48, 36):      # on a dark photo the glow is dim: look again for what a lower level separates
        count, found, stats, _ = cv2.connectedComponentsWithStats(((grey < level) & (near_red == 0)).astype(np.uint8))
        for i in range(1, count):
            x, y, w, h, area = stats[i]
            if area < 12 or w > 130 or h > 110 or abs(y + h / 2 - H / 2 + rise * (x + w / 2 - W / 2)) > 84:
                continue
            y0, y1, x0, x1 = max(y - 5, 0), min(y + h + 5, H), max(x - 5, 0), min(x + w + 5, W)
            part = (found[y0:y1, x0:x1] == i).astype(np.uint8)
            if labels[y0:y1, x0:x1][part > 0].any():
                continue
            ring = (cv2.dilate(part, disc(3)) - cv2.dilate(part, disc(1))).astype(bool)
            around = grey[y0:y1, x0:x1][ring]
            if len(around) and np.percentile(around, 25) > level + 32 and np.median(around) > level + 46:
                labels[y0:y1, x0:x1][part.astype(bool)] = len(kinds)
                kinds.append(False)
    return labels, len(kinds), kinds


def shown(p, labels, kinds):
    """Which parts of the (moved) label picture are drawn on frame p."""
    size = np.bincount(labels.ravel(), minlength=len(kinds)).astype(float)
    inked = np.where(cv2.cvtColor(p, cv2.COLOR_RGB2GRAY) < 95, 1.0, 0.0)
    reds = np.where(red(p), 1.0, 0.0)
    dark = np.bincount(labels.ravel(), inked.ravel(), len(kinds))
    rosy = np.bincount(labels.ravel(), reds.ravel(), len(kinds))
    return np.array([i > 0 and size[i] > 0 and (rosy[i] if kinds[i] else dark[i]) / size[i] > 0.6 for i in range(len(kinds))])


# ---- following the cards

def calibrate():
    import movie
    clips = {}
    with ThreadPoolExecutor(5) as pool:
        def load(name):
            m = movie.Movie(name, [])
            return name, [movie.pmf.rgb(f) for k in range(len(m.gops)) for f in m.raw(k)]
        clips = dict(pool.map(load, NAMES))
        moves = dict(pool.map(lambda card: (card, follow(card, clips)), range(CARDS)))
    MOVES.write_text("{\n" + ",\n".join(
        f'"{card}": {{' + ", ".join(f'"{n}": {json.dumps(h)}' for n, h in sorted(moves[card].items())) + "}"
        for card in range(CARDS)) + "\n}\n", encoding="utf-8", newline="\n")
    for card in range(CARDS):
        print(card, reference(card), "frames", min(moves[card]), "to", max(moves[card]), len(moves[card]))


def follow(card, clips):
    home, sift = reference(card), cv2.SIFT_create(contrastThreshold=0.02)
    match, base, out = cv2.BFMatcher(), {}, {}
    for name, clip in clips.items():
        labels, _, _ = strokes(clip[home], card)
        near = cv2.dilate((labels > 0).astype(np.uint8), disc(4)) * 255
        grey = cv2.cvtColor(clip[home], cv2.COLOR_RGB2GRAY)
        middle = np.zeros((H, W), np.uint8)
        middle[36:-36, 50:-50] = 255
        keys, codes = sift.detectAndCompute(grey, middle)
        part = cv2.resize(cv2.GaussianBlur(grey, (0, 0), 1.0), None, fx=0.45, fy=0.45, interpolation=cv2.INTER_AREA)
        small, more = sift.detectAndCompute(part, cv2.resize(middle, part.shape[::-1], interpolation=cv2.INTER_NEAREST))
        for key in small:                       # as large as the card is once it has dropped
            key.pt = (key.pt[0] / 0.45, key.pt[1] / 0.45)
        base[name] = [sift.detectAndCompute(grey, near), (keys + small, np.vstack([codes, more])), (small, more)]
    for n in range(max(home - BEFORE, 0), home + AFTER):
        a, b = [], []
        for name, clip in clips.items():
            keys, codes = base[name][0 if n <= home else 2 if n > home + 2 and card < CARDS - 1 and card != 9 else 1]
            here, there = sift.detectAndCompute(cv2.cvtColor(clip[n], cv2.COLOR_RGB2GRAY), None)
            if codes is None or there is None or len(here) < 2:
                continue
            for pair in match.knnMatch(codes, there, k=2):
                if len(pair) == 2 and pair[0].distance < 0.75 * pair[1].distance:
                    a.append(keys[pair[0].queryIdx].pt)
                    b.append(here[pair[0].trainIdx].pt)
        if len(a) < 12:
            continue
        a, b = np.float32(a), np.float32(b)
        move, good = cv2.findHomography(a, b, cv2.RANSAC, 2.0)
        if move is None or good.sum() < 14:
            continue
        corners = cv2.perspectiveTransform(np.float32([[[0, 0], [W, 0], [W, H], [0, H]]]), move)[0]
        area = cv2.contourArea(corners)
        if cv2.isContourConvex(corners) and 0.04 < area / (W * H) < 1.7 and move[0, 0] > 0:
            out[n] = [round(float(v), 7) for v in move.ravel()]
    return out


@functools.cache
def moves():
    return {int(c): steady(int(c), {int(n): np.array(h).reshape(3, 3) for n, h in frames.items()})
            for c, frames in json.loads(MOVES.read_text(encoding="utf-8")).items()}


def size(move):
    """(how much of its area the card keeps, where its middle is)"""
    corners = np.float32([[[0, 0], [W, 0], [W, H], [0, H], [W / 2, H / 2]]])
    there = cv2.perspectiveTransform(corners, move)[0]
    return cv2.contourArea(there[:4]) / (W * H), there[4]


def steady(card, found):
    """Without the frames that were matched wrongly. While the words are typed the card hardly moves; when it has dropped
    it lies still and small."""
    home = reference(card)
    out = {home: np.eye(3)}
    for n in range(home - 1, home - BEFORE - 1, -1):
        share, (x, y) = size(found[n]) if n in found else (0, (0, 0))
        out[n] = found[n] if 0.75 < share < 1.35 and abs(x - W / 2) < 45 and abs(y - H / 2) < 45 else out[n + 1]
    if card == CARDS - 1:
        for n in range(home + 1, home + 26):
            share, (x, y) = size(found[n]) if n in found else (0, (0, 0))
            out[n] = found[n] if 0.8 < share < 1.25 and abs(x - W / 2) < 30 and abs(y - H / 2) < 30 else out[n - 1]
        return out
    last = (1.0, np.float32([W / 2, H / 2]))
    for n in range(home + 1, home + AFTER):
        if n not in found:
            continue
        now = size(found[n])
        if now[0] <= last[0] * 1.08 and (last[0] > 0.28 or now[0] > last[0] * 0.8 and np.abs(now[1] - last[1]).max() < 14):
            out[n], last = found[n], now
    square = np.float32([[[0, 0], [W, 0], [W, H], [0, H]]])
    seen = sorted(out)
    for a, b in zip(seen, seen[1:]):            # a missed frame of the fall lies between its neighbours
        for n in range(a + 1, b):
            if a >= home:
                p, q = (cv2.perspectiveTransform(square, out[k])[0] for k in (a, b))
                out[n] = cv2.getPerspectiveTransform(square[0], (p + (q - p) * (n - a) / (b - a)).astype(np.float32))
    for n in range(home + 1, home + 12):        # a lying card: fill the gaps, on to where the next one covers it
        if n not in out and n - 1 in out and size(out[n - 1])[0] < 0.28:
            out[n] = out[n - 1]
    return out


# ---- the English

@functools.cache
def lettering(text, card):
    """[(share of the letters shown, RGBA of the frame)] is drawn on demand by letters(): here the full set, letter by
    letter, as (picture, count)."""
    lines, colour = [], BLACK
    for line in text.split("\n"):
        run = []
        for i, part in enumerate(line.split("*")):
            colour = RED if i % 2 else BLACK
            run += [(c, colour) for c in part]
        lines.append(run)
    scale = 3
    for size in range(60, 20, -1):
        face = gfx.font("serif-b", size * scale)
        tall = 1.28
        wide = [gfx.length("".join(c for c, _ in line), face, 0) / scale for line in lines]
        step = size * tall * 1.02
        if max(wide) <= ROOM[0] and step * len(lines) <= ROOM[1]:
            break
    return lines, size, tall, wide, step


def letters(text, card, count):
    """RGBA picture (over the reference frame) of the first count letters."""
    lines, size, tall, wide, step = lettering(text, card)
    scale = 3
    face = gfx.font("serif-b", size * scale)
    sheet = Image.new("RGBA", (W * scale, int(H * scale / tall)), (0, 0, 0, 0))
    pen = ImageDraw.Draw(sheet)
    left = count
    for i, line in enumerate(lines):
        x = (W - wide[i]) / 2 * scale + (-10 if i == 0 and len(lines) > 1 else 10 if len(lines) > 1 else 0) * scale
        y = (H / 2 + (i - len(lines) / 2 + 0.5) * step) * scale / tall
        text_so_far = ""
        for c, colour in line:
            if left <= 0:
                break
            at = x + gfx.length(text_so_far, face, 0)
            if c == "☆":
                cell = size * scale * 0.72
                gfx.star(pen, at + size * scale * 0.04, y - cell * 0.55, cell, colour + (255,), size * scale // 12)
            else:
                pen.text((at, y), c, font=face, fill=colour + (255,), anchor="lm")
            text_so_far += c
            left -= 1
    sheet = sheet.resize((W * 2, H * 2), Image.LANCZOS)
    rise = math.tan(math.radians(ANGLE[card]))                  # the baseline rises, the stems stay upright
    sheet = sheet.transform(sheet.size, Image.AFFINE, (1, 0, 0, rise, 1, -rise * W), Image.BICUBIC)
    ink = np.asarray(sheet.resize((W, H), Image.LANCZOS)).astype(np.float32)
    solid = ink[..., 3] / 255
    glow = cv2.dilate(solid, disc(2))
    glow = np.clip(cv2.GaussianBlur(glow, (0, 0), 2.6) * 1.5, 0, 1)
    alpha = np.maximum(glow, solid)
    body = np.where(solid[..., None] > 0, ink[..., :3], 0) * solid[..., None] + 255 * (1 - solid[..., None])
    return np.dstack([body, alpha])


def paste(frame, layer, share=1.0):
    alpha = layer[..., 3:] * share
    return frame * (1 - alpha) + layer[..., :3] * alpha


class Cards:
    """The cards of one movie; frame(n) gives its reference frames."""

    def __init__(self, name, frame):
        self.text = words()[name]
        self.card = {}
        for card in range(CARDS):
            base = frame(reference(card))
            labels, _, kinds = strokes(base, card)
            total = sum(c not in "*\n" for c in self.text[card])
            old = cv2.dilate((labels > 0).astype(np.uint8), disc(7))
            clean = cv2.inpaint(base, old, 3, cv2.INPAINT_TELEA)
            self.card[card] = {"base": base, "labels": labels, "kinds": kinds, "total": total, "clean": clean, "old": old,
                               "size": np.bincount(labels.ravel(), minlength=len(kinds)).astype(float)}

    def edit(self, n, picture):
        new, changed = picture.astype(np.float32), np.zeros((H, W), bool)
        for card in range(CARDS):
            move = moves()[card].get(n)
            if move is None or n < 108 + 32 * card - BEFORE:
                continue
            c = self.card[card]
            if n > reference(card):
                leave = self.dropped if card < CARDS - 1 else self.flashed
                new, changed = leave(new, changed, picture, c, card, move)
            else:
                new, changed = self.typed(new, changed, picture, c, card, move)
        return np.clip(np.rint(new), 0, 255).astype(np.uint8), changed

    def typed(self, new, changed, picture, c, card, move):
        labels = cv2.warpPerspective(c["labels"].astype(np.float32), move, (W, H), flags=cv2.INTER_NEAREST).astype(np.int32)
        seen = shown(picture, labels, c["kinds"])
        share = (c["size"] * seen).sum() / max(c["size"][1:].sum(), 1)
        if share < 0.008:
            return new, changed
        old = seen[labels].astype(np.uint8)
        around = cv2.dilate((labels > 0).astype(np.uint8), disc(14))
        here, count, _ = strokes(picture, card)     # letters that are still moving into place
        parts = np.bincount(here.ravel(), minlength=count)
        inside = np.bincount(here.ravel(), around.ravel().astype(float), count) / np.maximum(parts, 1)
        inside[0] = 0
        old = cv2.dilate(old | (inside > 0.7)[here].astype(np.uint8), disc(7))
        clean = cv2.inpaint(np.clip(new, 0, 255).astype(np.uint8), old, 3, cv2.INPAINT_TELEA).astype(np.float32)
        layer = letters(self.text[card], card, c["total"] + 9 if share > 0.93 else round(c["total"] * share))
        layer = cv2.warpPerspective(layer.astype(np.float32), move, (W, H), flags=cv2.INTER_LINEAR)
        return paste(clean, layer), changed | (old > 0) | (layer[..., 3] > 0.01)

    def flashed(self, new, changed, picture, c, card, move):
        """The last card loses its colour and goes under light and clock digits: exchange the words at the strength they
        have around each place."""
        if "face" not in c:
            c["face"] = paste(c["clean"].astype(np.float32), letters(self.text[card], card, 999))
        def drained(p):
            p = np.clip(p, 0, 255).astype(np.uint8)
            grey = np.repeat(cv2.cvtColor(p, cv2.COLOR_RGB2GRAY)[..., None], 3, 2)
            return np.where(cv2.dilate(red(p).astype(np.uint8), disc(1))[..., None] > 0, p, grey).astype(np.float32)
        def moved(p):
            return cv2.warpPerspective(p, move, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        base, face = moved(drained(c["base"])), moved(drained(c["face"]))
        def edges(p):
            return p - cv2.GaussianBlur(p, (0, 0), 5)
        want, here = edges(base), edges(picture.astype(np.float32))
        k = cv2.GaussianBlur((want * here).sum(2), (0, 0), 14) / (cv2.GaussianBlur((want * want).sum(2), (0, 0), 14) + 9)
        k = np.clip(k * 1.2, 0, 1)[..., None]
        diff = (face - base) * (np.abs(face - base).max(2, keepdims=True) > 5)
        return new + k * diff, changed | (np.abs(k * diff).max(2) > 2)

    def dropped(self, new, changed, picture, c, card, move):
        """The finished card shrinks away: move the difference between its English and its Japanese face along."""
        if "face" not in c:
            face = paste(c["clean"].astype(np.float32), letters(self.text[card], card, 999))
            c["face"] = face
            c["where"] = ((np.abs(face - c["base"]).max(2) > 6) * 255).astype(np.uint8)
        area = cv2.INTER_AREA if abs(np.linalg.det(move)) < 0.5 else cv2.INTER_LINEAR
        small = max(1, round(1 / math.sqrt(max(abs(np.linalg.det(move)), 0.05))))
        def moved(p):
            p = cv2.GaussianBlur(p.astype(np.float32), (0, 0), 0.4 * small) if small > 1 else p.astype(np.float32)
            return cv2.warpPerspective(p, move, (W, H), flags=cv2.INTER_LINEAR if area else 0)
        base, face, where = moved(c["base"]), moved(c["face"]), moved(c["where"]) / 255
        def soft(p):
            return cv2.GaussianBlur(cv2.cvtColor(np.clip(p, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32),
                                    (0, 0), 3)
        same = (cv2.blur(np.abs(soft(picture) - soft(base)), (15, 15)) < 28).astype(np.uint8)
        there = cv2.morphologyEx(same, cv2.MORPH_OPEN, disc(4)).astype(np.float32) * np.clip(where * 2, 0, 1)
        there = cv2.GaussianBlur(there, (0, 0), 0.8)[..., None]
        return new * (1 - there) + face * there, changed | (there[..., 0] > 0.01)


def cards(name, out):
    import movie
    m = movie.Movie(name, [])
    c = Cards(name, m.frame)
    rows = []
    for card in range(CARDS):
        one = c.card[card]
        found = one["base"].copy()
        found[one["labels"] > 0] = (0, 255, 0)
        face = paste(one["clean"].astype(np.float32), letters(c.text[card], card, 999))
        rows.append(np.hstack([found, one["clean"], np.clip(face, 0, 255).astype(np.uint8)]))
    rows += [np.zeros_like(rows[0])] * (-len(rows) % 3)
    picture = np.vstack([np.hstack(rows[i:i + 3]) for i in range(0, len(rows), 3)])
    cv2.imwrite(out, cv2.resize(picture, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)[..., ::-1])


if __name__ == "__main__":
    if sys.argv[1:] == ["calibrate"]:
        calibrate()
    elif sys.argv[1:2] == ["cards"] and len(sys.argv) == 4:
        cards(*sys.argv[2:])
    else:
        print(__doc__)
        sys.exit(2)
