"""English lettering in the movies (gfx/movies.tsv), drawn over the erased Japanese and re-encoded by pmf.py.

    python -X utf8 tools/movie.py draw [MOVIE..]           re-encode the movies (kept in work/mov/cache by content)
    python -X utf8 tools/movie.py sheet MOVIE OUT.png [STEP]   original above English, every STEP-th changed frame
    python -X utf8 tools/movie.py lines MOVIE [OUT.png]    the Japanese subtitles found in a movie, and their cues
    python -X utf8 tools/movie.py check                    every movie builds and keeps its layout, size and frames

gfx/movies.tsv has 6 columns: movie, first frame, last frame (inclusive), box x,y,w,h, style, text. "@name" rows define
styles. "=ID ID" as text takes the approved script lines (game codes dropped). Style keys are those of gfx.py plus:
  erase=none        the picture stays (a voiced line that had no subtitle)
  erase=fill:RRGGBB the area is painted flat
  erase=rows        each row of the area runs evenly from what is left of it to what is right of it
  erase=box         the whole area is inpainted
  erase=ink         the burned-in subtitles below the top of area are found by themselves (burned.py) and inpainted for
                    as long as they show, whatever the frames of the cues; `movie.py lines MOVIE` lists them. One that no
                    cue answers fails the check: it needs a cue, or a row with style erase=none and text - when it is a
                    bit of the picture
  erase=hat:T       bright strokes that stand T above their surroundings are inpainted
  erase=still:T     the same, but only strokes that are there all through the cue (the picture moves behind them)
  erase=plate:N     the area comes from frame N of the same shot
  erase=swap:N,M    a caption on a still shot (N without it, M with it): English at the strength the Japanese has
  area=x,y,w,h      what is erased (default: the text box)
  in=N out=N        frames of fade at the start and the end; blur=1 lets the text blur away as it leaves
  grow=N            hat and still: erase N pixels more around each letter (its shadow)
  linger=1          a subtitle: it stays on into the silence after its line until it can be read (CPS)
"=ID / ID" gives each line of an exchange its own row, with a dash. check fails a linger cue that shows for less than
SECONDS or has to be read faster than CPS_MAX.
The previews yokoku_chapter02-06 have no rows here: their words are in gfx/previews.tsv and tilt.py draws them."""
import functools
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import burned
import gfx
import pmf
import tilt
from burned import grown

ROOT = Path(__file__).resolve().parents[1]
CUES = ROOT / "gfx/movies.tsv"
CACHE = ROOT / "work/mov/cache"
DISC = ROOT / "work/extract/iso/PSP_GAME/USRDIR/TT1_PSP.CPK"
EXTRA = {"erase", "area", "in", "out", "blur", "grow", "linger"}
FPS = 30000 / 1001
CPS, CPS_MAX, SECONDS = 15, 17.5, 1.0     # reading speed aimed at and allowed, shortest subtitle
AROUND = 45                     # frames before the first and after the last subtitle that are searched too
JOBS = 5


# ---- sources

@functools.cache
def places():
    import cri
    with open(DISC, "rb") as f:
        return {Path(cri.filename(e)).stem: (cri.filename(e), e.off, e.csize) for e in cri.read_tables(f)[3]
                if cri.filename(e).endswith(".pmf")}


@functools.cache
def source(name):
    _, off, size = places()[name]
    with open(DISC, "rb") as f:
        f.seek(off)
        return f.read(size)


@functools.cache
def script():
    data = json.loads((ROOT / "script/event/A01.json").read_text(encoding="utf-8"))
    return {row["id"]: row["en"] for row in data["entries"]}


def spoken(text):
    if not text.startswith("="):
        return text.replace("\\n", "\n")
    said = []
    for turn in text[1:].split("/"):
        line = " ".join(script()[i] for i in turn.split())
        said.append(" ".join(re.sub(r"<[^>]*>", "", line).replace("\n", " ").split()))
    return said[0] if len(said) == 1 else "\n".join("- " + s for s in said)


def linger(rows):
    """Keep a linger cue on screen until it can be read, but never into the next cue."""
    out = []
    for i, (first, last, box, style, text) in enumerate(rows):
        if "linger" in style and text:
            need = first + round(max(len(text) / CPS, SECONDS + 0.2) * FPS) - 1
            after = min((r[0] for r in rows if r[0] > first), default=need + 2)
            last = max(last, min(need, after - 2))
        out.append((first, last, box, style, text))
    return out


def unreadable(rows):
    """(first frame, why, text) of every linger cue that goes by too fast."""
    for first, last, _, style, text in rows:
        seconds = (last - first + 1) / FPS
        if "linger" in style and text and (seconds < SECONDS or len(text) / seconds > CPS_MAX):
            yield first, f"{seconds:.2f} s, {len(text) / seconds:.0f} characters a second", text


def cues():
    """{movie: [(first, last, box, style, text)]}"""
    names, out = {}, {}
    for n, line in enumerate(CUES.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if len(cells) != 6:
            raise ValueError(f"movies.tsv:{n}: {len(cells)} columns, not 6")
        movie, first, last, box, style, text = cells
        try:
            merged = {}
            for token in style.split():
                key, _, value = token.partition("=")
                if token.startswith("@"):
                    merged.update(names[token])
                elif key in EXTRA:
                    merged[key] = value
                else:
                    merged.update(gfx.parse(token, {}))
            if movie.startswith("@"):
                names[movie] = merged
                continue
            out.setdefault(movie, []).append((int(first), int(last), gfx.numbers(box), merged, "" if text == "-" else spoken(text)))
        except (ValueError, KeyError) as error:
            raise ValueError(f"movies.tsv:{n}: {error!r}") from None
    out = {name: linger(rows) for name, rows in out.items()}
    for name, cards in tilt.words().items():
        if sorted(cards) != list(range(tilt.CARDS)):
            raise ValueError(f"previews.tsv: {name} has cards {sorted(cards)}")
        out[name] = [(tilt.reference(0) - tilt.BEFORE, tilt.reference(tilt.CARDS - 1) + tilt.AFTER, (0, 0, tilt.W, tilt.H),
                      {"erase": "none", "words": repr(sorted(cards.items()))}, "")]
    return out


# ---- finding the Japanese

def hat(picture, level):
    grey = cv2.cvtColor(picture, cv2.COLOR_RGB2GRAY)
    return grown(cv2.morphologyEx(grey, cv2.MORPH_TOPHAT, np.ones((9, 9), np.uint8)) > level, 2)


# ---- drawing

@functools.cache
def lettering(text, key, w, h):
    """(RGBA picture of the box, how it was set)"""
    style = {k: v for k, v in key if k not in EXTRA}
    style["clear"] = "none"
    made, how = gfx.paint(Image.new("RGBA", (w, h)), (0, 0, w, h), style, text)
    return np.asarray(made).astype(np.float32), how


def strength(n, first, last, style):
    share = 1.0
    if int(style.get("in", 0)):
        share = min(share, (n - first + 1) / (int(style["in"]) + 1))
    if int(style.get("out", 0)):
        share = min(share, (last - n + 1) / (int(style["out"]) + 1))
    return max(share, 0.0)


class Movie:
    def __init__(self, name, rows):
        self.name, self.rows, self.data = name, rows, source(name)
        self.w, self.h = pmf.size(self.data)
        self.packs = pmf.packs(self.data)
        self.gops, at = [], 0
        for a, b, n in pmf.gops(self.packs):
            self.gops.append((a, b, at, at + n))
            at += n
        self.frames = at
        self.top, self.lines, self.lost = 0, [], []     # find(): the strip with the Japanese subtitles, those the cues
        #                                                 answer and those no cue answers

    def raw(self, k):
        a, b, first, last = self.gops[k]
        got = pmf.decode(self.data, b"".join(p for p, _ in self.packs[a:b]))
        if len(got) != last - first:
            raise ValueError(f"{self.name}: group {k} decodes to {len(got)} frames, not {last - first}")
        return got

    def frame(self, n):
        k = next(k for k, g in enumerate(self.gops) if g[2] <= n < g[3])
        return pmf.rgb(self.raw(k)[n - self.gops[k][2]])

    def touched(self):
        """Groups with a cue or a Japanese subtitle in them."""
        spans = [r[:2] for r in self.rows if r[4] or r[3].get("erase") != "none" or "words" in r[3]]
        spans += [(line.first, line.last) for line in self.lines]
        return [k for k, (_, _, a, b) in enumerate(self.gops) if any(f < b and e >= a for f, e in spans)]

    def find(self, pool):
        """The Japanese subtitles from the first ink cue to the last, those between the cues too."""
        ink = [row for row in self.rows if row[3].get("erase") == "ink"]
        if not ink:
            return
        self.top = min(gfx.numbers(s["area"])[1] for *_, s, _ in ink)
        first, last = min(r[0] for r in ink) - AROUND, max(r[1] for r in ink) + AROUND

        def read(k):
            strips = [pmf.rgb(f)[self.top:] for f in self.raw(k)]
            return (np.array([np.packbits(burned.letters(s)) for s in strips]),
                    np.array([cv2.cvtColor(np.ascontiguousarray(s), cv2.COLOR_RGB2GRAY) for s in strips]))
        groups = [k for k, (_, _, a, b) in enumerate(self.gops) if a <= last and b > first]
        bits, grey = zip(*pool.map(read, groups))
        found = burned.Finder(self.top, np.concatenate(bits), np.concatenate(grey)).lines(self.gops[groups[0]][2])
        self.lines = [line for line in found if (self.cue(line) or [0, 0, 0, {}])[3].get("erase") == "ink"]
        self.lost = [line for line in found if not self.cue(line)]

    def cue(self, line):
        """The cue that is there for most of a Japanese line."""
        return next((r for r in self.rows if min(line.last, r[1]) - max(line.first, r[0]) >= (line.last - line.first) / 2), None)

    def prepare(self, pool):
        """The Japanese subtitles, and the reference frames of the other cues."""
        self.find(pool)
        need = set()
        for first, last, _, s, _ in self.rows:
            kind, _, value = s.get("erase", "ink").partition(":")
            if kind in ("plate", "swap"):
                need |= {int(v) for v in value.split(",")}
            if kind == "hat":
                need |= {self.clamp(n, first, last, s) for n in (first, last)}
            if kind == "still":
                a, b = self.clamp(first, first, last, s), self.clamp(last, first, last, s)
                need |= {a + (b - a) * i // 5 for i in range(6)}
        self.stills = {n: self.frame(n) for n in need}
        self.masks = {}
        for first, last, _, s, _ in self.rows:
            kind, _, value = s.get("erase", "ink").partition(":")
            if kind == "still":
                a, b = self.clamp(first, first, last, s), self.clamp(last, first, last, s)
                self.masks[first, last] = hat(np.min([self.stills[a + (b - a) * i // 5] for i in range(6)], 0), int(value))

    @staticmethod
    def clamp(n, first, last, s):
        """The nearest frame of the cue at full strength."""
        return min(max(n, first + int(s.get("in", 0))), last - int(s.get("out", 0)))

    @staticmethod
    def swap(new, cut, made, clean, full):
        """Take the Japanese out and put the English in at the strength the Japanese has here, column by column: it stays
        under whatever slides over it. clean and full are frames of the same still shot without and with the caption."""
        clean, full = clean[cut].astype(np.float32), full[cut].astype(np.float32)
        english = clean + (made[..., :3] - clean) * made[..., 3:] / 255
        def edges(p):
            return p - cv2.GaussianBlur(p, (0, 0), 4)
        want = edges(full - clean)
        shown = (edges(new[cut].astype(np.float32) - clean) * want).sum((0, 2))
        whole = (want * want).sum((0, 2))
        share = cv2.GaussianBlur(np.vstack([shown, whole]).astype(np.float32), (0, 0), sigmaX=5, sigmaY=0.01)
        k = np.clip(share[0] / (share[1] + 1e-3), 0, 1)[None, :, None]
        new[cut] = np.clip(np.rint(new[cut] + k * (english - full)), 0, 255).astype(np.uint8)

    def edit(self, n, picture):
        """(picture with English, changed pixels) or None."""
        new, changed = picture.copy(), np.zeros((self.h, self.w), bool)
        live = [row for row in self.rows if row[0] <= n <= row[1]]
        japanese = [line.at(n) for line in self.lines if line.first <= n <= line.last]
        if japanese:
            y0 = self.top - 8
            inside = np.vstack([np.zeros((8, self.w), bool), np.any(japanese, 0)])
            new[y0:] = cv2.inpaint(new[y0:], inside.astype(np.uint8), 3, cv2.INPAINT_TELEA)
            changed[y0:] |= inside
        for first, last, box, s, _ in live:
            kind, _, value = s.get("erase", "ink").partition(":")
            x, y, w, h = gfx.numbers(s["area"]) if "area" in s else box
            cut = np.s_[y:y + h, x:x + w]
            if kind in ("none", "swap", "ink"):
                continue
            if kind == "fill":
                new[cut] = gfx.colour(value)[:3]
                changed[cut] = True
                continue
            if kind == "plate":
                new[cut] = self.stills[int(value)][cut]
                changed[cut] = True
                continue
            if kind == "rows":  # each row runs from the pixels left of the area to those right of it
                left = new[y:y + h, max(x - 3, 0):x].astype(np.float32).mean(1, keepdims=True)
                right = new[y:y + h, x + w:x + w + 3].astype(np.float32).mean(1, keepdims=True)
                run = (np.arange(w, dtype=np.float32) + 0.5)[None, :, None] / w
                new[cut] = np.rint(left * (1 - run) + right * run).astype(np.uint8)
                changed[cut] = True
                continue
            if kind == "box":
                mask = np.ones((self.h, self.w), bool)
            elif kind == "still":
                mask = self.masks[first, last]
            else:
                ref = self.clamp(n, first, last, s)
                mask = hat(picture, int(value))
                if ref != n and ref in self.stills:
                    mask |= grown(hat(self.stills[ref], int(value)), 1 if "blur" in s else 0)
            if "grow" in s:
                mask = grown(mask, int(s["grow"]))
            inside = np.zeros_like(mask)
            inside[cut] = mask[cut]
            if inside.any():
                y0, y1 = max(y - 8, 0), min(y + h + 8, self.h)
                new[y0:y1] = cv2.inpaint(new[y0:y1], inside[y0:y1].astype(np.uint8), 3, cv2.INPAINT_TELEA)
                changed |= inside
        for first, last, (x, y, w, h), s, text in live:
            if not text:
                continue
            made, _ = lettering(text, tuple(sorted(s.items())), w, h)
            if s.get("erase", "").startswith("swap:"):
                self.swap(new, np.s_[y:y + h, x:x + w], made, *(self.stills[int(v)] for v in s["erase"][5:].split(",")))
                changed[y:y + h, x:x + w] = True
                continue
            share, alpha, ink = strength(n, first, last, s), made[..., 3:] / 255, made[..., :3] * made[..., 3:] / 255
            if "blur" in s and n > last - int(s["out"]):
                soft = 0.6 * (n - (last - int(s["out"])))
                alpha, ink = cv2.GaussianBlur(alpha, (0, 0), soft)[..., None], cv2.GaussianBlur(ink, (0, 0), soft)
            part = new[y:y + h, x:x + w].astype(np.float32)
            new[y:y + h, x:x + w] = np.clip(np.rint(part * (1 - alpha * share) + ink * share), 0, 255).astype(np.uint8)
            changed[y:y + h, x:x + w] |= alpha[..., 0] > 0.004
        return new, changed

    def group(self, k):
        """The packs of group k in English."""
        a, b, first, _ = self.gops[k]
        old = self.raw(k)
        new = []
        for i, frame in enumerate(old):
            picture, changed = self.edit(first + i, pmf.rgb(frame))
            new.append(pmf.put(frame, picture, changed) if changed.any() else frame)
        return pmf.fit(self.packs[a:b], np.array(new))

    def build(self, pool):
        self.prepare(pool)
        out, worst, todo = bytearray(self.data), 0, self.touched()
        for k, (data, crf) in zip(todo, pool.map(self.group, todo)):
            a, b, *_ = self.gops[k]
            out[pmf.HDR + a * pmf.PACK:pmf.HDR + b * pmf.PACK] = data
            worst = max(worst, crf)
        print(f"{self.name}: {len(todo)} of {len(self.gops)} groups, coarsest crf {worst}", flush=True)
        return bytes(out)


class Preview(Movie):
    """A preview with words typed over photo cards: tilt.py knows the cards, cues() gives it one row for all of them."""

    def prepare(self, pool):
        self.cards = tilt.Cards(self.name, self.frame)

    def edit(self, n, picture):
        return self.cards.edit(n, picture)


def maker(name, rows):
    return (Preview if name in tilt.NAMES else Movie)(name, rows)


def convert(name, rows, pool):
    code = b"".join((ROOT / "tools" / f).read_bytes() for f in ("movie.py", "burned.py", "pmf.py", "gfx.py"))
    if name in tilt.NAMES:
        code += (ROOT / "tools/tilt.py").read_bytes() + tilt.MOVES.read_bytes()
    key = hashlib.sha1(source(name) + repr(rows).encode() + code).hexdigest()
    path = CACHE / f"{name}_{key[:16]}.pmf"
    if not path.is_file():
        data = maker(name, rows).build(pool)
        CACHE.mkdir(parents=True, exist_ok=True)
        for old in CACHE.glob(f"{name}_{'?' * 16}.pmf"):
            old.unlink()
        path.write_bytes(data)
    return path.read_bytes()


def edits(names=None):
    """{path in the UMD CPK: bytes} for the build; every file keeps its size."""
    todo = {m: rows for m, rows in cues().items() if not names or m in names}
    with ThreadPoolExecutor(JOBS) as pool:
        return {places()[m][0]: convert(m, rows, pool) for m, rows in todo.items()}


def sheet(name, out, step=15):
    data = next(iter(edits([name]).values()))
    rows = cues()[name]
    want = sorted({n for f, e, *_ in rows for n in range(f, e + 1) if (n - f) % step == 0 or n == e})
    old, new = Movie(name, rows), Movie(name, rows)
    new.data, new.packs = data, pmf.packs(data)

    def pair(k):
        a, b = old.gops[k][2:]
        here = [n for n in want if a <= n < b]
        if not here:
            return []
        x, y = old.raw(k), new.raw(k)
        got = []
        for n in here:
            t = np.vstack([pmf.rgb(x[n - a]), pmf.rgb(y[n - a])])
            cv2.putText(t, str(n), (3, 14), 0, 0.45, (255, 255, 0), 1, cv2.LINE_AA)
            got.append(t)
        return got
    with ThreadPoolExecutor(JOBS) as pool:
        tiles = [t for ts in pool.map(pair, range(len(old.gops))) for t in ts]
    wide = 5
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % wide)
    picture = np.vstack([np.hstack(tiles[i:i + wide]) for i in range(0, len(tiles), wide)])
    cv2.imwrite(out, picture[..., ::-1])
    print(out, picture.shape, len(want), "frames")


def lines(name, out=None):
    """List the Japanese subtitles found in a movie; OUT.png shows each with its mask in red."""
    movie = Movie(name, cues()[name])
    with ThreadPoolExecutor(JOBS) as pool:
        movie.find(pool)
        found = movie.lost + movie.lines
        for line in found:
            text = "NO CUE" if line in movie.lost else repr(movie.cue(line)[4][:50])
            print(line.first, line.last, int(line.mask.sum()), len(line.moved), text, sep="\t")
        if out:
            def tile(line):
                strip = movie.frame((line.first + line.last) // 2)[movie.top:].copy()
                seen = strip.copy()
                seen[line.mask] = (255, 0, 0)
                cv2.putText(strip, f"{line.first}-{line.last}", (3, 14), 0, 0.45, (255, 255, 0), 1, cv2.LINE_AA)
                return np.vstack([strip, seen])
            tiles = list(pool.map(tile, found))
            tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 4)
            cv2.imwrite(out, np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])[..., ::-1])
    return bool(movie.lost)


def misfits(todo):
    """Rows whose text doesn't fit its box or whose box or frames are wrong. Renders no movie."""
    bad = []
    for name, rows in todo.items():
        w, h = pmf.size(source(name))
        bad += [f"{name} {first}: {why}: {text[:40]!r}" for first, why, text in unreadable(rows)]
        for first, last, box, s, text in rows:
            if text:
                try:
                    lettering(text, tuple(sorted(s.items())), box[2], box[3])
                except ValueError as error:
                    bad.append(f"{name} {first}: {error}: {text[:40]!r}")
            if box[0] + box[2] > w or box[1] + box[3] > h or first > last:
                bad.append(f"{name} {first}: bad box or frames")
    return bad


def check():
    todo = cues()
    bad = misfits(todo)
    if not bad:
        for path, data in edits().items():
            name = Path(path).stem
            bad += [f"{name}: {p}" for p in pmf.problems(source(name), data)]
            m = Movie(name, todo[name])
            m.data, m.packs = data, pmf.packs(data)
            with ThreadPoolExecutor(JOBS) as pool:
                list(pool.map(m.raw, m.touched()))      # raises when a frame is missing
                old = Movie(name, todo[name])
                old.find(pool)
            bad += [f"{name}: the Japanese subtitle at frames {x.first}-{x.last} has no cue" for x in old.lost]
    print("\n".join(bad + [f"movies: {len(todo)}, {len(bad)} problems"]))
    return bool(bad)


def main(args):
    if args[:1] == ["draw"]:
        edits(args[1:] or None)
    elif args[:1] == ["sheet"]:
        sheet(args[1], args[2], *(int(a) for a in args[3:]))
    elif args[:1] == ["lines"]:
        return lines(*args[1:3])
    elif args == ["check"]:
        return check()
    else:
        print(__doc__)
        return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
