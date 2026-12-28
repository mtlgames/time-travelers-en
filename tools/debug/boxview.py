"""Every string that is not a story line (viewer.py), in the box the game draws it in, one shot per string or screenful.

    python -X utf8 tools/debug/boxview.py [GROUP ..] [--jobs 4] [--iso PATH] [--limit N] [--out work/qa/boxes]

A stage (stages.py) stops just before the box opens. The route opens it, and the breakpoint of textlog.Tap swaps the
strings the game sets for ours: BOXES says which of them, counted from the state on. Pages are cut as the build cuts them
(translate.paged). Output: OUT/shots/<group>/<id>[_p<page>].png (the crop of the group; a list shows several strings, so
the shot has the name of the first), OUT/log.txt (one "TEXT <n>" per string drawn, n = its number in OUT/strings.tsv),
OUT/problems.tsv (never drawn, or longer than the text object holds). A shot whose strings and stage are unchanged is
skipped (OUT/done.json)."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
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
import stages  # noqa: E402
import textlog  # noqa: E402
import viewer  # noqa: E402
import warp  # noqa: E402

sys.path.append(str(warp.ROOT / "tools"))
import gametext  # noqa: E402
import layout  # noqa: E402
import marker  # noqa: E402
import translate  # noqa: E402


RATE = 0x104  # of a text object: letters a frame, twice


def whole(texts):
    """One string per hit."""
    return texts


def call(texts):
    """A subtitle is set whole, to centre it, then row by row (the stage's own line has three)."""
    rows = texts[0].split("\n")
    return [texts[0]] + [r + ("\n" if i + 1 < len(rows) else "") for i, r in enumerate(rows)] + [""] * (3 - len(rows))


def title(texts):
    """TIPS NET: the text before "$" is the row of the list."""
    return [t.split("$")[0] for t in texts]


def numbered(texts):
    """The list draws the number itself: the text after the wide space."""
    return [t.partition("\u3000")[2] for t in texts]


def notice(texts):
    """A notice sets one string per row, three of them."""
    rows = re.split(r"\n", texts[0])
    return rows[:3] + [""] * (3 - len(rows))


def call_times(texts):
    """[(suffix, route)]: a subtitle types a letter a frame from frame 13 on (RATE); two rows show at a time."""
    rows = texts[0].split("\n")
    ends = [7 + len("".join(rows[:n])) for n in range(1, len(rows) + 1)]  # later, blank rows scroll it away
    if len(rows) < 3:
        return [("", f"8 -;!fast;{ends[-1]} -")]
    return [("_a", f"8 -;!fast;{ends[1]} -"), ("", f"{ends[2] - ends[1] + 6} -")]


def named(texts):
    """The folders of the TIPS list; the first string is their "???"."""
    return texts[1:]


def notice_rows(texts):
    return texts[0].split("\n")


def chart_notice(texts):
    """Puts the chart in its warning state (measure.py "!notice"); one row: with the game's own one-row message."""
    one = "" if "\n" in texts[0] else "!poke 8aedfdc=8ad097c;"
    return [("", one + "!poke 893d340=1021;" + "".join(f"!poke {0x8ad19f8 + 4 * i:x}=893d338;" for i in range(7)) + "100 -")]


class Box:
    """rest: every string set after the last hit is the last hit again (a screen that sets its text each frame)."""

    def __init__(self, stage, route, hits, area=(0, 0, 480, 272), per=1, fill=whole, rest=False):
        self.stage, self.route, self.hits, self.area, self.per, self.fill = stage, route, hits, area, per, fill
        self.rest = rest

    def steps(self, texts):
        return self.route(texts) if callable(self.route) else [("", self.route)]


# group: stage, route, which of the strings set on the way (0 = first), crop, strings per shot, how they are handed out
BOXES = {
    "phone_call": Box("call", call_times, [0, 1, 2, 3], (80, 204, 400, 272), 1, call),
    "phone_response": Box("call_choice", "220 -", [0, 1], (100, 40, 380, 236), 2),
    "phone_mail_title": Box("mail_list", "6 right;50 -", [0, 1, 2, 3], (80, 46, 420, 246), 4),
    "phone_mail": Box("mail_list", "6 circle;80 -", [0], (90, 40, 390, 250)),
    "phone_mail_reply": Box("mail", "6 circle;90 -", [3, 4], (0, 56, 480, 216), 2),
    "phone_diary": Box("diary_list", "6 circle;80 -", [0], (46, 36, 480, 246)),
    "phone_tips_title": Box("net_list", "6 right;50 -", [0, 1, 2, 3, 4], (50, 40, 430, 246), 5, title),
    "phone_tips": Box("net_page", "6 right;80 -", [2],(50, 30, 450, 250)),
    "phone_dialog": Box("net_list", "6 circle;60 -", [7], (0, 100, 480, 172)),
    "chapter": Box("card", "260 -", [3], (0, 60, 480, 172)),
    "chart": Box("card", "260 -", [2], (0, 60, 480, 172)),
    "character": Box("special_card", "260 -", [2], (0, 60, 480, 172)),
    "choice": Box("choice", "6 down;120 -", [0, 1], (100, 60, 380, 236), 2),
    "qte": Box("qte", "6 circle;300 -", [0, 1, 2, 3], (90, 0, 390, 272), 4),
    "ending": Box("time_stop", "560 -", [0], (0, 90, 480, 250)),
    "hint": Box("time_stop", "560 -;6 square;150 -", [1], (0, 60, 480, 250)),
    "stop_list": Box("stop_list", "6 right;60 -", [0, 1, 2, 3], (0, 20, 480, 250), 4, numbered),
    "menu": Box("options", "6 right;60 -", [0, 1, 2], (0, 80, 480, 172), 1, notice),
    "system": Box("options", "6 right;60 -", [0, 1, 2], (0, 80, 480, 172), 1, notice),
    "help_list": Box("menu_help", "6 circle;300 -", [0, 1, 2, 3, 4, 5], (0, 20, 480, 250), 6),
    "help_title": Box("help_row", "6 circle;200 -", [0], (0, 0, 480, 60)),
    "help": Box("help_row", "6 circle;200 -", [1], (60, 30, 440, 230)),
    "tutorial": Box("guide", "6 circle;300 -", [16], (0, 60, 480, 200)),
    "tutorial_notice": Box("time_lock", "200 -", [0, 1, 2], (0, 70, 480, 202), 1, notice),
    "outline": Box("outline", "20 -", [0], (0, 0, 480, 272), rest=True),
    "outline_chapter": Box("page", "6 left;300 -", [0], (240, 0, 480, 40)),
    "outline_hour": Box("page", "6 left;300 -", [1], (240, 0, 480, 40)),
    "tip_filter": Box("tips_all", "6 cross;300 -;6 circle;300 -", list(range(8)), (0, 0, 480, 272), 9, named),
    "tip_category": Box("tips_all", "6 circle;200 -;6 circle;200 -", [6], (0, 0, 480, 60)),
    "dialog_option": Box("menu", "5*{6 down;20 -};6 circle;300 -", [1, 2], (0, 80, 480, 192), 2),
    "navigation": Box("chart", chart_notice, [0, 1], (0, 80, 480, 192), 1, notice_rows),
    # the screens of these are seen in the tours; here every string of the phone's program is read once, on one row
    "phone_ui": Box("phone", "10 square;6 square+circle;10 square;300 -", [10], (150, 226, 480, 256), rest=True),
}
# credits: stage, frames between two shots, shots, shots with a press of circle before them (the staff roll starts beside
# a scene that still waits for the player). Which rows were drawn is told by their text.
ROLLS = {"staffroll": ("roll", 90, 140, 30), "phone_credits": ("phone_roll", 240, 60, 0)}


def stem(key):
    return re.sub("[:?]", "_", key)


def pieces(entry):
    """The strings the build makes of an entry: [(suffix, text)]."""
    text = gametext.compose(entry, entry["en"]).replace("\\\\n", "\n").replace("\\n", "\n")  # Lua source has two
    if marker.group(entry) not in layout.PAGE:
        return [("", text)]
    pages = translate.paged(text)
    return [(f"_p{i}" if len(pages) > 1 else "", page) for i, page in enumerate(pages, 1)]


def box_of(group, texts):
    """A notice of one or two rows opens a lower window than the options' notice of three."""
    short = group in ("menu", "system") and texts[0].count("\n") < 2
    return BOXES["navigation" if short else group]


def jobs(group, rows):
    """[(name of the shot, [(id, text)])]"""
    box = BOXES[group]
    parts = [(e["id"], suffix, text) for _, e in rows if marker.group(e) == group for suffix, text in pieces(e)
             if not e["id"].startswith("Tuto_List")]  # menu_tutorial.lua only counts that file (docs/text_unshown.tsv)
    out = []
    for at in range(0, len(parts), box.per):
        chunk = parts[at:at + box.per]
        if at:
            chunk += parts[:box.per - len(chunk)]  # no empty row at the end of the last list
        out.append((stem(chunk[0][0]) + chunk[0][1], [(key, text) for key, _, text in chunk]))
    return out


class Viewer:
    """One emulator that shows any of the boxes."""

    def __init__(self, iso, out):
        self.iso, self.out, self.game, self.empty = iso, out, None, {}

    def show(self, box, texts):
        """(shots, what is wrong). A shot has to differ from the same box with empty strings: a string can be set long
        before its box opens, or after the shot."""
        shots, note = self.shoot(box, texts)
        for suffix, shot in shots:
            if (box, suffix) not in self.empty:
                self.empty.update({(box, name): blank for name, blank in self.shoot(box, texts, blank=True)[0]})
            change = ImageChops.difference(shot, self.empty[box, suffix]).convert("L").point(lambda v: 255 * (v > 60))
            if change.histogram()[255] < 12:
                note += f"; not visible{suffix}"
        return shots, note.strip("; ")

    def shoot(self, box, texts, blank=False):
        state = stages.path(box.stage, self.iso)
        if self.game is None:
            self.game = film.preview.resume(self.iso, self.out, state)
            self.tap = textlog.Tap(self.game, self.swap)
        self.fill = dict(zip(box.hits, box.fill([t.replace("%s", "28").replace("%d", "28") for t in texts])))
        if blank:
            self.fill = dict.fromkeys(self.fill, "")
        self.count, self.drawn, self.last = 0, set(), box.hits[-1] if box.rest else None
        stages.reload(self.game, state)
        self.tap.seen.clear()
        self.tap.cut.clear()
        self.tap.objects.clear()
        shots = []
        for suffix, route in box.steps(texts):
            before, fast, route = route.rpartition("!fast;")
            if fast:  # type a call's subtitle at a letter a frame; the voice sets the pace in the game
                stages.play(self.game, before.strip(";"))
                for text_object in set(self.tap.objects):
                    self.game.write(text_object + RATE, struct.pack("<2f", 1, 1))
            stages.play(self.game, route)
            with Image.open(self.game.run.shot("final.png")) as shot:
                shots.append((suffix, shot.convert("RGB").crop(box.area)))
        missing = [t for hit, t in self.fill.items() if hit not in self.drawn]
        return shots, "; ".join([f"not drawn: {t!r}" for t in missing] + self.tap.cut)

    def swap(self, raw):
        hit, self.count = self.count, self.count + 1
        if self.last is not None:
            hit = min(hit, self.last)
        if hit in self.fill:
            self.drawn.add(hit)
            return self.fill[hit].encode("cp932")
        # a hit of the box we have no string for: blank it, or the stage's own text looks like one of ours
        return b"" if self.box_hits and hit in self.box_hits else None

    box_hits = ()

    def close(self):
        if self.game:
            self.game.run.close()
        self.game = None


def roll(group, rows, iso, out):
    """Film a credit roll. Returns {id: ""} for the rows the game drew, {id: "not drawn"} for the others."""
    stage, step, count, presses = ROLLS[group]
    game = film.preview.resume(iso, out / f"run_{group}", stages.path(stage, iso))
    folder = out / "shots" / group
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    said = set()
    try:
        tap = textlog.Tap(game)
        for i in range(count):
            game.play(f"6 circle;{step - 6} -" if i < presses else f"{step} -")
            with Image.open(game.run.shot("final.png")) as shot:
                if shot.convert("L").getextrema()[1] > 60:
                    shot.convert("RGB").save(folder / f"{group}_{i:03}.png")
        said = {raw.decode("cp932", "replace").replace("\\n", "\n").strip() for _, raw in tap.seen}
    finally:
        game.run.close()
    return {e["id"]: "" if gametext.compose(e, e["en"] or e["jp"]).replace("\\n", "\n").strip() in said else "not drawn"
            for _, e in rows if marker.group(e) == group}


def twins(folder, texts):
    """{name: what is wrong} for shots of different strings that are the same picture: the box shows another string.
    texts: {"group/name": the strings of the shot}"""
    first, bad = {}, {}
    for name, said in texts.items():
        shots = [folder / f"{name}{suffix}.png" for suffix in ("_a", "")]
        picture = b"".join(hashlib.sha256(p.read_bytes()).digest() for p in shots if p.exists())
        if not picture:
            continue
        other = first.setdefault((name.split("/")[0], picture), name)
        if texts[other] != said:
            bad[name] = f"same picture as {other}"
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("groups", nargs="*", metavar="GROUP", help=", ".join([*BOXES, *ROLLS]))
    ap.add_argument("--again", action="store_true", help="shoot these groups again: a patch changed their screen")
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_en.iso")
    ap.add_argument("--out", type=Path, default=warp.ROOT / "work/qa/boxes")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="shots per group")
    ap.add_argument("--check", action="store_true", help="only tell whether every string was shot as it is now, without a problem")
    a = ap.parse_args()
    a.iso, a.out = a.iso.resolve(), a.out.resolve()
    a.out.mkdir(parents=True, exist_ok=True)
    rows = viewer.entries()
    viewer.write_strings(a.out / "strings.tsv", rows)
    memory = a.out / "done.json"
    done = json.loads(memory.read_text(encoding="utf-8")) if memory.exists() else {}
    font = viewer.font_key()
    todo, current, texts = queue.Queue(), {}, {}
    for group in BOXES:
        for name, parts in jobs(group, rows):
            box = box_of(group, [t for _, t in parts])
            key = hashlib.sha256(repr((font, box.stage, stages.STAGES[box.stage], box.steps([t for _, t in parts]),
                                      box.hits, box.area, parts))
                                 .encode()).hexdigest()[:16]
            current[f"{group}/{name}"] = [i for i, _ in parts]
            texts[f"{group}/{name}"] = box.fill([t for _, t in parts])
            if group in (a.groups or BOXES) and (a.again or done.get(f"{group}/{name}", [None])[0] != key):
                todo.put((group, name, parts, key, 0))
    if a.limit:
        kept, seen = [], {}
        while not todo.empty():
            job = todo.get()
            seen[job[0]] = seen.get(job[0], 0) + 1
            kept += [job] if seen[job[0]] <= a.limit else []
        for job in kept:
            todo.put(job)
    old = todo.qsize()
    for group in ROLLS:
        key = hashlib.sha256(repr((font, ROLLS[group], [e["en"] for _, e in rows if marker.group(e) == group])).encode())
        key = key.hexdigest()[:16]
        ids = {f"{group}/{e['id']}": e["id"] for _, e in rows if marker.group(e) == group}
        current.update({name: [i] for name, i in ids.items()})
        if group in (a.groups or ROLLS) and (a.again or any(done.get(name, [None])[0] != key for name in ids)):
            old += 1
            if a.check:
                continue
            drawn = roll(group, rows, a.iso, a.out)
            done.update({name: [key, drawn[i]] for name, i in ids.items()})
    done = {name: result for name, result in done.items() if name in current}
    fine = viewer.accepted(rows)
    if a.check:
        noted = [name for name, (_, note) in done.items() if note and not fine.issuperset(current[name])]
        print(f"{old} shots or rolls are missing or old, {len(noted)} have a problem", *noted[:20], sep="\n")
        return bool(old or noted)
    lock = threading.Lock()
    print(f"{todo.qsize()} shots to make", flush=True)

    def work(number):
        view = Viewer(a.iso, a.out / f"run_{number}")
        while True:
            try:
                group, name, parts, key, tries = todo.get_nowait()
            except queue.Empty:
                break
            box = box_of(group, [t for _, t in parts])
            view.box_hits = box.hits
            folder = a.out / "shots" / group
            try:
                shots, note = view.show(box, [text for _, text in parts])
                folder.mkdir(parents=True, exist_ok=True)
                for suffix, shot in shots:
                    shot.save(folder / f"{name}{suffix}.png")
                result = [key, note]
            except Exception as error:  # a dead emulator: a new one, and the shot twice more
                view.close()
                if tries < 2:
                    todo.put((group, name, parts, key, tries + 1))
                    continue
                result = [None, f"{type(error).__name__}: {error}"]
            with lock:
                done[f"{group}/{name}"] = result
                if len(done) % 100 == 0:
                    memory.write_text(json.dumps(done), encoding="utf-8")
                    print(f"{todo.qsize()} left", flush=True)
        view.close()

    with ThreadPoolExecutor(a.jobs) as pool:
        for job in [pool.submit(work, i) for i in range(a.jobs)]:
            job.result()
    memory.write_text(json.dumps(done), encoding="utf-8")
    for name, note in twins(a.out / "shots", {name: texts[name] for name in done if name in texts}).items():
        done[name] = [done[name][0], f"{done[name][1]}; {note}".strip("; ")]
    numbers = {e["id"]: n for n, e in rows}
    shown = {i for name, (key, note) in done.items() if key for i in current[name] if not note or i in fine}
    (a.out / "log.txt").write_text("".join(f"TEXT {numbers[i]:x}\n" for i in sorted(shown)), encoding="utf-8")
    bad = sorted((name, note) for name, (_, note) in done.items() if note and not fine.issuperset(current[name]))
    (a.out / "problems.tsv").write_text("".join(f"{name}\t{note}\n" for name, note in bad), encoding="utf-8")
    print(f"{len(shown)} strings shown, {len(bad)} shots to look at ({a.out / 'problems.tsv'})")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
