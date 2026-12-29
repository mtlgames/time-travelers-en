"""Every story line in the game's own message box, checked by machine and laid out for the visual review.

    python -X utf8 tools/debug/viewer.py [--iso PATH] [--jobs 4] [--only REGEX] [--limit N] [--out work/qa/lines]

Each worker keeps one emulator and loads a state from just before a box opens, puts the line into the event's text pool,
runs on and shoots. Speech uses P02A_0140:0 (a long voice), narration P02A_0000:2. The box shows two rows, so a speech line
of three rows is shot twice: its first two rows, then whole. Waits are cut to one unit (<W1>, <WV1>) and the typing runs at
full speed, in RAM only: tools/debug/film.py is for timing.

The same frame with an empty line is the background, so what differs is the text: rows and right edge must match the
measured width. Output: OUT/shots/<id>[_a].png (text area), OUT/log.txt ("TEXT <n>" per line proven, n = its number in
strings.tsv), OUT/problems.tsv. A line whose string and ISO are unchanged is skipped (OUT/done.json)."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import queue
import re
import struct
import sys
import threading

from PIL import Image, ImageChops

sys.path.append(str(Path(__file__).resolve().parent))
import film  # noqa: E402
import warp  # noqa: E402

sys.path.append(str(warp.ROOT / "tools"))
import gametext  # noqa: E402
import latin  # noqa: E402
import layout  # noqa: E402
import marker  # noqa: E402
import patches  # noqa: E402

AREA = (20, 186, 460, 272)  # the text rows, ruby space included
SPEED_AT, SPEED = 0x0891F190, 0x3C043F80  # lui $a0, 1.0: a letter an update
# kind: event, route from its opening to the state, entry, route from the state to the box
STAGES = {"speech": ("P02A_0140", "300 -", 0, "60 -"),
          "narration": ("P02A_0000", "3*{6 circle;300 -}", 2, "6 circle;20 -")}


def entries():
    """[(number, entry)] of every string shown in the game, in a fixed order: the numbers of strings.tsv."""
    out = []
    for path in sorted((warp.ROOT / "script").rglob("*.json")):
        for e in json.loads(path.read_bytes())["entries"]:
            if marker.group(e) and not marker.unused(e):
                out.append((len(out) + 1, e))
    return out


def accepted(rows):
    """Ids whose problem is settled: the game never draws the string (docs/text_unshown.tsv: id, reason), or its shot was
    looked at and is fine (docs/shots_judged.tsv: id, the English in that shot, what it shows). New English, new look."""
    def table(name):
        text = (warp.ROOT / "docs" / name).read_text(encoding="utf-8")
        return [line.split("\t") for line in text.splitlines() if line and not line.startswith("#")]
    english = {e["id"]: e["en"].replace("\n", "\\n") for _, e in rows}
    return ({i for i, reason in table("text_unshown.tsv") if reason}
            | {i for i, en, seen in table("shots_judged.tsv") if seen and english.get(i) == en})


def write_strings(path, rows):
    path.write_text("".join(f"{e['id']}\t{n:x}\n" for n, e in rows), encoding="utf-8")


def cover(out, drawn):
    """OUT/log.txt and OUT/strings.tsv for textcover.py from the strings a tour drew (cp932 text as set by the game)."""
    import gametext
    said = {plain(text) for text in drawn}
    rows = entries()
    write_strings(out / "strings.tsv", rows)
    shown = [n for n, e in rows if plain(gametext.compose(e, e["en"])) in said]
    (out / "log.txt").write_text("".join(f"TEXT {n:x}\n" for n in shown), encoding="utf-8")
    return len(shown)


def plain(text):
    """Without codes, breaks and spaces: a screen cuts its text into rows."""
    return re.sub(r"^:[a-z]+=.*?:pos=[\d,]+:|<[^>]*>|\\n|\s", "", text)


def quick(text):
    return re.sub(r"<(WV?)\d+>", r"<\g<1>1>", text)


class Viewer:
    """One emulator; show() puts one string on the stage."""

    def __init__(self, iso, out, states):
        self.iso, self.out, self.states = iso, out, states
        self.game = None
        self.blank = {}

    def start(self, state):
        self.close()
        self.game = film.preview.resume(self.iso, self.out, state)

    def close(self):
        if self.game:
            self.game.run.close()
            self.game = None

    def load(self, kind):
        state, base, pool, offset = self.states[kind]
        if self.game is None:
            self.start(state)
        run = self.game.run
        run.ws.call("game.state.load", path=str(state), wait=True)
        run.base = run.ws.call("cpu.status")["us"]
        run.keys = None
        self.game.frame = 0
        return base, pool, offset

    def put(self, kind, text):
        base, (start, length), offset = self.load(kind)
        raw = text.encode("cp932") + b"\0"
        if offset + len(raw) > length:
            raise ValueError(f"{len(raw)} bytes, the pool holds {length - offset} from this line on")
        self.game.write(warp.RAM + base + start + offset, raw)
        self.game.write(SPEED_AT, struct.pack("<I", SPEED))

    def grab(self):
        import base64
        shot = self.game.run.ws.call("gpu.buffer.screenshot")
        return Image.open(io.BytesIO(base64.b64decode(shot["uri"].split(",")[1]))).convert("RGB").crop(AREA)

    def show(self, kind, text, route):
        self.put(kind, text)
        self.game.play(STAGES[kind][3] + ";" + route)
        return self.grab()

    def background(self, kind, route):
        if (kind, route) not in self.blank:
            # same presses, no text but a dot for each part: a line without <B> takes the presses as page turns
            empty = "＊" + "<B>".join("." * (route.count("circle") + 1)) if kind == "narration" else "X「 」"
            self.blank[kind, route] = self.show(kind, empty, route)
        return self.blank[kind, route]


def ink(shot, back):
    """[(top, bottom, left, right)] of the rows of what differs from the background."""
    diff = ImageChops.difference(shot, back).convert("L").point(lambda v: 255 if v > 60 else 0)
    w, h = diff.size
    data = diff.tobytes()
    filled = [any(data[y * w:(y + 1) * w]) for y in range(h)]
    rows, top = [], None
    for y in range(h + 1):
        if y < h and filled[y]:
            top = y if top is None else top
        elif top is not None:
            box = diff.crop((0, top, w, y)).getbbox()
            rows.append((top + AREA[1], y + AREA[1], box[0] + AREA[0], box[2] + AREA[0]))
            top = None
    return rows


def plan(entry):
    """[(suffix, text, route, rows on screen)] to shoot for one line."""
    group = marker.group(entry)
    text = quick(gametext.compose(entry, entry["en"]))
    kind = "speech" if "「" in text and group == "event" else "narration"
    shown = [r for r in layout.CODE.sub("", "\n".join(gametext.shown(entry))).split("\n")]
    typed = lambda n: (n + 45 + 19) // 20 * 20  # noqa: E731  frames, in steps of 20 so backgrounds are shared
    if kind == "narration":
        # each <B> stops the typing until a press
        parts = [len(layout.CODE.sub("", part)) for part in text.replace("\\n", " ").split("<B>")]
        return kind, [("", text, ";6 circle;".join(f"{typed(n)} -" for n in parts), shown)]
    shots = []
    if len(shown) > 2:
        head = "\\n".join(text.split("\\n")[:2])
        for tag in re.findall(r"<(TIP)\d+>", head)[len(re.findall("</TIP>", head)):]:
            head += f"</{tag}>"
        shots.append(("_a", head + "」", f"{typed(len(''.join(shown[:2])))} -", shown[:2]))
    shots.append(("", text, f"{typed(len(''.join(shown)) + 20 * (len(shown) > 2))} -", shown[-2:]))
    return kind, shots


def check(shot, back, rows, entry):
    """What is wrong with a drawn line, by its ink."""
    found = [r for r in ink(shot, back) if r[1] - r[0] >= 4]
    lines = [r for r in rows if r.strip()]
    if not found and lines:
        return "nothing drawn"
    group = marker.group(entry)
    want = max(layout.pixels(r.rstrip(), group) for r in lines) if lines else 0
    left, right = min(r[2] for r in found), max(r[3] for r in found)
    # the wait triangle adds 16 px when the last row of a narration is the longest
    spare = 24 if group == "narration" else 14
    return "" if -14 <= right - left - want <= spare else f"ink is {right - left} px wide, the text {want}"


def font_key():
    """Changes when the build would make other letters, widths or program code: every shot is old then.
    Hashes canonical uncompressed fonts (pack=False) so lossless font recompression does not invalidate unchanged glyphs."""
    fonts = latin.fonts(warp.ROOT / "work/extract", pack=False)
    program = patches.eboot((warp.ROOT / "work/extract/EBOOT.ELF").read_bytes())
    return hashlib.sha256(b"".join(fonts[name] for name in sorted(fonts)) + program).hexdigest()[:12]


def make_states(iso, out):
    states = {}

    def one(kind):
        event, route, entry, _ = STAGES[kind]
        folder = out / "states"
        folder.mkdir(parents=True, exist_ok=True)
        route_key = hashlib.sha256(repr(STAGES[kind]).encode()).hexdigest()[:6]
        path = folder / f"{kind}_{route_key}_{film.stamp(iso)}.ppst"
        if not path.exists():
            game = warp.Game(iso, folder / f"run_{kind}")
            try:
                game.warp(event)
                game.play(route)
                game.run.save_state(str(path))
            finally:
                game.run.close()
        game = film.preview.resume(iso, folder / f"run_{kind}", path)
        try:
            ram = game.ram()
        finally:
            game.run.close()
        data = warp.events.events()[event]
        base = re.search(warp.table_pattern(data), ram).start() - 16
        offset, = struct.unpack_from("<I", ram, base + warp.text_entries(data)[entry])
        states[kind] = (path, base, struct.unpack_from("<2I", ram, base + 4), offset)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(one, STAGES))
    return states


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_en.iso")
    ap.add_argument("--out", type=Path, default=warp.ROOT / "work/qa/lines")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="", help="regular expression on the string id")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--check", action="store_true", help="only tell whether every line was shot as it is now, without a problem")
    a = ap.parse_args()
    a.iso, a.out = a.iso.resolve(), a.out.resolve()
    shots = a.out / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    warp.events.events()
    rows = entries()
    write_strings(a.out / "strings.tsv", rows)
    memory = a.out / "done.json"
    done = json.loads(memory.read_text(encoding="utf-8")) if memory.exists() else {}
    todo, todo_keys = queue.Queue(), {}
    font = font_key()
    lines = [(n, e) for n, e in rows if marker.group(e) in ("event", "narration") and re.search(a.only, e["id"])]
    for n, e in lines[:a.limit or None]:
        kind, steps = plan(e)
        key = hashlib.sha256(repr((steps, font)).encode()).hexdigest()[:16]
        if done.get(e["id"], [None])[0] != key:
            todo.put((n, e, kind, steps, key, 0))
            todo_keys[e["id"]] = key
    total, lock = todo.qsize(), threading.Lock()
    print(f"{total} lines to show", flush=True)
    fine = accepted(rows)
    if a.check:
        noted = [e["id"] for _, e in lines if done.get(e["id"], [None, ""])[1] and e["id"] not in fine]
        print(f"{len(noted)} have a problem", *noted[:20], sep="\n")
        return bool(total or noted)
    states = make_states(a.iso, a.out)

    def work(number):
        view = Viewer(a.iso, a.out / f"run_{number}", states)
        while True:
            try:
                n, e, kind, steps, key, tries = todo.get_nowait()
            except queue.Empty:
                break
            try:
                problems = []
                for suffix, text, route, shown in steps:
                    back = view.background(kind, route)
                    shot = view.show(kind, text, route)
                    shot.save(shots / f"{re.sub('[:?]', '_', e['id'])}{suffix}.png")
                    problems.append(check(shot, back, shown, e))
                result = [key, "; ".join(p for p in problems if p)]
            except Exception as error:  # a dead emulator: start a new one, try the line once more
                view.close()
                view.blank = {}
                if tries < 2:
                    todo.put((n, e, kind, steps, key, tries + 1))
                    continue
                result = [None, f"{type(error).__name__}: {error}"]
            with lock:
                done[e["id"]] = result
                if len(done) % 100 == 0:
                    memory.write_text(json.dumps(done), encoding="utf-8")
                    print(f"{todo.qsize()} left", flush=True)
        view.close()

    with ThreadPoolExecutor(a.jobs) as pool:
        for job in [pool.submit(work, i) for i in range(a.jobs)]:
            job.result()
    memory.write_text(json.dumps(done), encoding="utf-8")
    numbers = {e["id"]: n for n, e in rows}
    shown = [i for i, (key, _) in done.items() if key and i in numbers]
    (a.out / "log.txt").write_text("".join(f"TEXT {numbers[i]:x}\n" for i in shown), encoding="utf-8")
    bad = sorted((i, note) for i, (_, note) in done.items() if note and i in numbers and i not in fine)
    (a.out / "problems.tsv").write_text("".join(f"{i}\t{note}\n" for i, note in bad), encoding="utf-8")
    print(f"{len(shown)} lines shown, {len(bad)} to look at ({a.out / 'problems.tsv'})")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
