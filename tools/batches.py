"""Translation batches for Time Travelers: the skill's batches.py (tools/batches_core.py, unchanged) with this game's
text format. Commands: split, check, merge, fix, lint, pairs, chapters, fit, terms (`--help` lists them).

`en` in script/ is flowing English. tools/gametext.py turns it into the game's string (speaker, prefixes, line breaks).
Rows with the same Japanese in the same kind of box share one translation: only the first is batched, merge and fix
fill in the others. Rows without Japanese words (TIME LOCK, ……) are converted by the build and need no English."""
from collections import defaultdict
import functools
import json
from pathlib import Path
import re
import sys

import batches_core as core
import gametext
import layout
import marker
import reserve

ROOT = core.ROOT
SCRIPT = core.SCRIPT
EACH = {"event", "narration", "tip", "tip_media", "help", "tutorial"}  # every row is translated in its own context
HOURS = ("A01 P01 C01 P02 C02 H02 S02 R02 P03 C03 H03 S03 R03 P04 C04 H04 S04 R04 P05 C05 H05 S05 R05 "
         "P06 C06 H06 S06 R06 M07 I01 I02 I03 I04 I05 I06").split()
ROUTES = {"A": "Prologue", "P": "Detective (Kamiya)", "C": "Newscaster (Hina)", "H": "Student (Yuri)",
          "S": "Con Artist (Shindo)", "R": "Ressenti", "M": "Time Traveler (Mikoto)", "I": "Interlude"}
CODES = re.compile(r"<[^>\n]*>")


@functools.cache
def loaded():
    out = []
    for path in sorted(SCRIPT.rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        entries = []
        for raw in doc["entries"]:
            group = marker.group(raw)
            if not group or marker.unused(raw):
                continue
            seen = gametext.view(raw)
            entries.append({"id": raw["id"], "jp": seen["jp"], "en": raw["en"], "speaker": seen["speaker"],
                            "form": seen["form"], "box": group, "bytes": raw["max"], "notes": raw["notes"], "_row": raw})
        out.append((path, doc, entries))
    return out


def docs():
    for _, _, entries in loaded():
        for e in entries:
            e["en"] = e["_row"]["en"]
    yield from loaded()


def write_doc(path, doc):
    for e in doc["entries"]:
        if e.get("en"):
            e["status"] = "done"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def same(entry):
    """Rows with the same value show the same text in the same kind of box."""
    box = entry["box"]
    if box in EACH:
        return entry["id"]
    return ("numbered" if box in ("stop_list", "ending") else box, entry["jp"])


@functools.cache
def firsts():
    out = {}
    for _, _, entries in loaded():
        for e in entries:
            out.setdefault(same(e), e["id"])
    return out


def japanese(entry):
    return bool(core.JAPANESE.search(CODES.sub("", entry["jp"])))


def needs_english(entry):
    return japanese(entry) and not entry["en"]


def limit_label(entry):
    """What fits, in characters: a soft target. check measures pixels."""
    box = entry["box"]
    label = f"~{layout.capacity(box)}" if box in layout.ROWS or box in layout.PAGE else "free"
    return label + (f", {entry['bytes']} bytes" if entry["bytes"] and entry["bytes"] < 60 else "")


def width_problems(entry, en):
    bad = layout.problems(entry["box"], en, **reserve.options(entry["id"], entry["box"]))
    if entry.get("bytes"):
        try:
            code = "utf8" if entry["_row"]["form"] == "utf8" else "cp932"
            size = len(gametext.compose(entry["_row"], en).encode(code))
            if size > entry["bytes"]:
                bad.append(f"{size} bytes, the slot holds {entry['bytes']}")
        except UnicodeEncodeError:
            pass  # reported as unencodable
    return bad


def encodable(char):
    return " " <= char <= "~" or char == "é" or char in EXTRA


EXTRA = set(layout.EXTRA)


def problems(entry, en, terms):
    out = SHARED_PROBLEMS(entry, en, terms)
    if entry["box"] == "phone_tips_title" and en.count("$") != entry["jp"].count("$"):
        out.append("keep the $ that separates the two titles")
    if [c for c in CODES.findall(en) if c == "<B>"] and re.search(r"<B>\s*$|^\s*<B>", en):
        out.append("<B> is a pause between two parts, not at an end")
    if entry["form"] in ("speech", "thought", "narration") and re.search(r"[「」＊]", en):
        out.append("write only the spoken words: the build adds the speaker and brackets")
    if "/" in en and " / " in en and " / " in entry["jp"]:
        out.append("' / ' marks a line break of the original: write \\n if a break is needed, else a space")
    return out


def sections():
    """[(name, [entries])] of the whole script in reading order. A scene brings its chart title and choices with it,
    a file the titles, time stops and hints of its other scenes."""
    by_file = {path.relative_to(SCRIPT).as_posix(): entries for path, _, entries in docs()}
    used, out = set(), []

    def add(name, entries):
        fresh = [e for e in entries if e["id"] not in used]
        used.update(e["id"] for e in fresh)
        if fresh:
            out.append((name, fresh))

    side = defaultdict(list)
    for e in by_file["chart.json"] + by_file["scenario.json"]:
        side[e["notes"].split(" option")[0]].append(e)
    for file in HOURS:
        scenes = {}
        for e in by_file[f"event/{file}.json"]:
            scenes.setdefault(e["id"].split(":")[0], []).append(e)
        rows = []
        for scene, lines in scenes.items():
            rows += side.pop(scene, []) + lines
        for scene in sorted(k for k in side if k.startswith(file)):
            rows += side.pop(scene)
        add(f"{file} {ROUTES[file[0]]}", rows)
    add("Other chart titles", [e for rows in side.values() for e in rows])
    titles = by_file["tip/Tip_List_ja.cfg.json"]
    tips = []
    for i, title in enumerate(titles, 1):
        tips += [title] + by_file.get(f"tip/TIP{i:03}_ja.cfg.json", [])
    for i in range(0, len(tips), 150):
        add(f"TIPS part {i // 150 + 1}", tips[i:i + 150])
    kinds = [("TIPS part 7", "tip/"), ("Recaps", "outline/"), ("Help", "help/"), ("Tutorials", "tutorial/"),
             ("Quiz", "qte/"), ("System", "system.json"), ("Menus", "lua/")]
    for name, start in kinds:
        add(name, [e for f, entries in by_file.items() if f.startswith(start) for e in entries])
    calls = [e for f, entries in by_file.items() if f.startswith("call/") for e in entries if firsts()[same(e)] == e["id"]]
    for i in range(0, len(calls), 700):
        add(f"TT Phone calls part {i // 700 + 1}", calls[i:i + 700])
    for name, start in [("TT Phone mail", "phone/mail"), ("TT Phone diary", "phone/diary"), ("TT Phone tips", "phone/tips"),
                        ("Staff roll", "staffroll"), ("Rest", "")]:
        add(name, [e for f, entries in by_file.items() if f.startswith(start) for e in entries])
    return out


def story(_synopsis):
    first = firsts()
    out = []
    for name, entries in sections():
        rows = [e for e in entries if japanese(e) and first[same(e)] == e["id"]]
        if rows:
            out.append((name, rows))
    return out


def chapters(synopsis, out):
    """The shared writer, told that repeated and textless rows need no chapter of their own."""
    every = core.index
    wanted = {e["id"] for _, rows in story(synopsis) for e in rows}
    first = firsts()
    core.index = lambda: {k: e for k, e in every().items()
                          if japanese(e) and (k in wanted or first[same(e)] not in wanted)}
    try:
        return SHARED_CHAPTERS(synopsis, out)
    finally:
        core.index = every


def split(size):
    """Batches in reading order. Never mixes two sections unless both are short."""
    core.TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in core.existing() for r in core.read_tsv(p)}
    number = max((int(p.stem[1:]) for p in core.existing()), default=0)
    batches, cur, chars, section = [], [], 0, ""
    for name, entries in story(None):
        for e in entries:
            if not needs_english(e) or e["id"] in taken:
                continue
            n = len(CODES.sub("", e["jp"]))
            if cur and (chars + n > size or len(cur) >= 220 or name != section and chars > size // 3):
                batches.append((section, cur))
                cur, chars = [], 0
            cur.append(e)
            chars += n
            section = name
    if cur:
        batches.append((section, cur))
    terms = core.glossary()
    for section, batch in batches:
        number += 1
        name = f"b{number:03d}"
        path = core.TL / f"{name}.tsv"
        lines = [f"{e['id']}\t{gametext.speakers().get(e['speaker'], e['speaker'])}\t{e['form']}\t{limit_label(e)}\t{e['jp']}"
                 for e in batch]
        assert all(line.count("\t") == 4 and "\n" not in line for line in lines)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        jps = " ".join(CODES.sub("", e["jp"]) + " " + e["speaker"] for e in batch)
        used = [f"{j}\t{ens[0]}\n" for jpl, ens, _ in terms for j in jpl if core.has_term(jps, j)]
        (ROOT / f"build/terms_{name}.txt").write_text("".join(used) or "(no glossary terms in this batch)\n",
                                                      encoding="utf-8", newline="\n")
        print(f"{name}\t{len(batch)}\t{sum(len(e['jp']) for e in batch)}\t{section}")
    print(f"{len(batches)} new batches, {len(taken)} ids already batched")


def merge(new, overwrite):
    """Write the English, and give it to every row with the same Japanese that had the same English before."""
    entries = core.index()
    groups = defaultdict(list)
    for e in entries.values():
        groups[same(e)].append(e)
    full = dict(new)
    for key, en in new.items():
        old = entries[key]["en"]
        for e in groups[same(entries[key])]:
            if e["id"] not in new and e["en"] in ("", old):
                full[e["id"]] = en
    SHARED_MERGE(full, overwrite)


def composed(entries):
    """Every row the build inserts against its box, rows without English of their own (？？？, symbol runs) too."""
    return [f"{i}: {p}" for i, e in entries.items()
            if marker.group(e["_row"]) and not marker.unused(e["_row"]) and not needs_english(e)
            for p in gametext.composed_problems(e["_row"])]


def check_all(entries, terms, strict):
    status = SHARED_CHECK_ALL(entries, terms, strict)
    bad = composed(entries)
    print(f"composed rows: {len(bad)} problems", *bad[:200], sep="\n")
    return 1 if status or bad else 0


SHARED_PROBLEMS, SHARED_CHAPTERS, SHARED_MERGE = core.problems, core.chapters, core.merge
SHARED_CHECK_ALL, core.check_all = core.check_all, check_all
core.TOKEN = re.compile(r"<[^>\n]*>")
core.FREE = {"\\n"}
core.VARIABLE = r"%[sd]"
core.HONORIFICS = {"さん": "-san", "ちゃん": "-chan", "くん": "-kun", "君": "-kun", "様": "-sama", "先生": "-sensei",
                   "先輩": "-senpai"}
core.stub = lambda en, jp="": []  # layout.rows never leaves an orphaned word
for f in (docs, write_doc, needs_english, limit_label, width_problems, encodable, story, problems, chapters, split, merge):
    setattr(core, f.__name__, f)
core.entry_key = lambda entry: entry["id"]
core.lines = lambda en: CODES.sub("", layout.tidy(en)).split("\n")
core.width = lambda line, entry: layout.pixels(line, entry["box"]) if entry else len(line)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:2] in ([], ["-h"], ["--help"]):
        print(__doc__ + "\n" + core.__doc__)
    else:
        sys.exit(core.main(sys.argv[1:]))
