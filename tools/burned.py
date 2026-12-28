"""The subtitles burned into a movie: which pixels are Japanese letters, frame by frame. movie.py erases them.

They are white letters with a dark rim in two fixed rows. They are typed one after the other; when the first row is full
it scrolls up in a few frames and the typing goes on below it. A letter is hard to see while the picture behind it is
bright, but it stands still, so what is found in any frame of a line counts for the whole line."""
import cv2
import numpy as np

RIM = np.ones((5, 5), np.uint8)
STILL = 6                       # frames a letter that is searched for stands still, at least
ROWS, ROW, KANA = (223, 254), 15, 9     # top and height of the two rows, small kana above each
COLUMNS = (78, 402)             # the columns they use (20 letters, centred)
STEP = ROWS[1] - ROWS[0]        # how far a full row scrolls up
LETTER = 16                     # width of a letter
FULL = 150                      # columns with letters in an upper row, at least
LEAST = 40                      # pixels of letters that make a subtitle
BEFORE, AFTER = 90, 15          # frames a line can show before and after its letters are clearly seen


def letters(picture):
    """White strokes with a dark rim (bool)."""
    low, high = picture.min(2), picture.max(2)
    white = (low > 200).astype(np.uint8)
    thin = white & (1 - cv2.morphologyEx(white, cv2.MORPH_OPEN, RIM))
    return (thin & cv2.dilate((high < 90).astype(np.uint8), RIM)).astype(bool)


def grown(mask, by):
    return cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * by + 1, 2 * by + 1))).astype(bool)


def lowered(mask, by):
    out = np.zeros_like(mask)
    out[by:] = mask[:len(mask) - by]
    return out


class Line:
    """One subtitle: first and last frame, its strokes, and at(n), the pixels to erase in frame n."""

    def __init__(self, first, last, strokes):
        self.first, self.last, self.strokes = first, last, strokes
        self.mask = grown(strokes, 3)
        self.since = np.full(strokes.shape, first, np.int32)
        self.until = np.full(strokes.shape, last, np.int32)
        self.moved = {}     # frames in which the row scrolls

    def at(self, n):
        if n in self.moved:
            return self.moved[n]
        return self.mask & (self.since <= n) & (n <= self.until)

    def move(self, by):
        """Count frames from another start."""
        self.first, self.last, self.since, self.until = self.first + by, self.last + by, self.since + by, self.until + by
        self.moved = {n + by: mask for n, mask in self.moved.items()}


class Finder:
    def __init__(self, top, bits, grey):
        """grey: the strip below line top of every frame; bits: its letters(), packed, one row a frame."""
        self.top, self.grey, self.shape = top, grey, grey.shape[1:]
        self.rows = [y - top for y in ROWS]
        where = np.zeros(self.shape, bool)
        for y in self.rows:
            where[y:y + ROW, COLUMNS[0]:COLUMNS[1]] = True
        run = bits & np.packbits(where)
        for k in range(1, STILL):
            run[:-k] &= bits[k:]
            run[-k:] = 0
        self.still = run.copy()     # letters that stand still for STILL frames around a frame
        for k in range(1, STILL):
            self.still[k:] |= run[:-k]

    def seen(self, n):
        return np.unpackbits(self.still[n], count=self.shape[0] * self.shape[1]).reshape(self.shape).astype(bool)

    def seeds(self):
        """Runs of frames with the same still letters."""
        start, seen, most = None, None, 0
        for n in range(len(self.still) + 1):
            now = self.seen(n) if n < len(self.still) else np.zeros(self.shape, bool)
            size = now.sum()
            if start is not None and (size < LEAST or size < 0.2 * most or (now & seen).sum() < 0.4 * min(size, most)):
                yield start, n - 1
                start = None
            if size < LEAST:
                continue
            if start is None:
                start, seen, most = n, now, size
            seen, most = seen | now, max(most, size)

    def runs(self):
        """[(first, last, strokes)] of what letters() sees clearly."""
        found = []
        for a, b in self.seeds():
            count = np.zeros(self.shape, np.int32)
            for n in range(a, b + 1):
                count += self.seen(n)
            mask = count >= max(2, (b - a + 1) // 20)
            upper = mask[self.rows[0]:self.rows[0] + ROW]
            if upper.any(0).sum() < FULL:   # a line only wraps when its first row is full: these are bits of the picture
                upper[:] = False
            if mask.sum() < LEAST:
                continue
            if found and found[-1][1] >= a - AFTER and (found[-1][2] & mask).sum() > 0.5 * min(found[-1][2].sum(), mask.sum()):
                a, _, old = found.pop()
                mask = mask | old
            found.append((a, b, mask))
        return [f for f in found if f[1] - f[0] + 1 >= STILL]

    def bright(self, n):
        return cv2.morphologyEx(self.grey[n], cv2.MORPH_TOPHAT, RIM) > 45

    def strokes(self, mask, a, b):
        """The letters, and what letters() is too coarse for: the small kana above a row, dots and full stops, and the
        letters that were typed last."""
        near, late = np.zeros_like(mask), np.zeros_like(mask)
        two = mask[self.rows[0]:self.rows[0] + ROW].any()
        for y in self.rows:
            here = np.flatnonzero(mask[y:y + ROW].any(0))
            if len(here):
                near[max(y - KANA, 0):y + ROW, max(here[0] - 2 * LETTER - 2, 0):here[-1] + 2 * LETTER + 2] = True
                right = COLUMNS[1] if two else self.shape[1] - here[0] + LETTER     # one row is centred
                late[max(y - KANA, 0):y + ROW, here[-1] - 2:right] = True
        count = np.zeros(self.shape, np.int32)
        for n in range(a, b + 1):
            count += self.bright(n)
        out = mask | (near & (count >= max(STILL, (b - a + 1) // 8)))
        end = min(b + 3, len(self.grey) - 1)
        last = [self.bright(n) & cv2.dilate((self.grey[n] < 100).astype(np.uint8), RIM).astype(bool)
                for n in range(max(b - STILL, a), end + 1)]
        for one, two in zip(last, last[1:]):
            out |= late & one & two
        return out

    def contrast(self, strokes, frames):
        """How much brighter the strokes are than what is right beside them, for a range of frames."""
        part = self.grey[frames.start:frames.stop]
        ys, xs = np.nonzero(strokes)
        yr, xr = np.nonzero(grown(strokes, 1) & ~strokes)
        return part[:, ys, xs].mean(1) - part[:, yr, xr].mean(1)

    def time(self, line, before, after):
        """When each letter shows: from the first frame it is clearly seen back and forth until its contrast is gone."""
        frames = range(max(line.first - BEFORE, before, 0), min(line.last + AFTER, after, len(self.grey) - 1) + 1)
        line.since[:], line.until[:] = line.last + 1, line.first - 1
        for y in self.rows:
            for x in range(0, self.shape[1], LETTER):
                cell = np.zeros(self.shape, bool)
                cell[max(y - KANA, 0):y + ROW, x:x + LETTER] = True
                cell &= line.strokes
                if not cell.any():
                    continue
                c = self.contrast(cell, frames)
                pair = np.minimum(c[:-1], c[1:])
                inside = slice(max(line.first - 2 - frames.start, 0), line.last + 3 - frames.start)
                top = pair[inside].max()
                clear = np.flatnonzero(pair[inside] > 0.5 * top) + inside.start
                i, k = clear[0], clear[-1] + 1
                while i > 0 and c[i - 1] > 0.3 * top:
                    i -= 1
                while k < len(c) - 1 and c[k + 1] > 0.3 * top:
                    k += 1
                box = np.s_[max(y - KANA - 3, 0):y + ROW + 3, max(x - 3, 0):x + LETTER + 3]
                line.since[box] = np.minimum(line.since[box], frames[i] - 2)
                line.until[box] = np.maximum(line.until[box], frames[k] + 2)
        line.first = int(line.since[line.mask].min())
        line.last = int(line.until[line.mask].max())

    def scroll(self, one, two):
        """Line one is the first row of line two while it is still the only one: follow it up."""
        upper = two.strokes.copy()
        upper[self.rows[0] + ROW:] = False
        if not upper.any() or two.first - one.last > 2 * STILL:
            return
        whole = grown(upper, 3)
        frames = range(max(one.last - 3 * STILL, one.first), min(two.first + 3 * STILL, two.last) + 1)
        fits = np.array([self.contrast(lowered(upper, by), frames) for by in range(STEP + 1)])
        usual = np.percentile(self.contrast(upper, range(two.first, two.last + 1)), 50)
        by = fits.argmax(0)
        if fits[:, 0].max() < 0.4 * usual or by[0] < STEP - 1 or by[-1] > 1:
            return
        start = int(np.flatnonzero(by < STEP)[0])
        stop = int(np.flatnonzero(by > 0)[-1]) + 1
        one.strokes = one.strokes | lowered(upper, STEP)
        one.mask = one.mask | lowered(whole, STEP)
        one.last = one.until[:] = frames[start] - 1
        self.time(one, one.first, one.last)
        one.last = min(one.last, frames[start] - 1)
        first = frames[min(stop, len(frames) - 1)]
        for k in range(max(start - 1, 0), min(stop + 1, len(frames))):
            below = two.mask & (two.since <= max(first, frames[k]) + 2)     # what is typed under it already
            below[:self.rows[0] + ROW + 3] = False
            steps = {int(by[j]) for j in (k - 1, k, k + 1) if 0 <= j < len(frames)}     # a frame can show two of them
            two.moved[frames[k]] = grown(np.any([lowered(whole | below, d) for d in steps], 0), 1)
        two.since[:self.rows[0] + ROW + 3] = first
        two.first = min(two.moved)

    def lines(self, start):
        """Every subtitle, frames counted from start."""
        runs = self.runs()
        out = [Line(a, b, self.strokes(mask, a, b)) for a, b, mask in runs]
        for k, line in enumerate(out):
            before = runs[k - 1][1] + 1 if k else 0
            after = runs[k + 1][0] - 1 if k + 1 < len(runs) else len(self.grey)
            self.time(line, before, after)
        for one, two in zip(out, out[1:]):
            self.scroll(one, two)
        for line in out:
            line.move(start)
        return out
