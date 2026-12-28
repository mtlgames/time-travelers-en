"""The English disc: script/, the extended font, the code patches, redrawn graphics and movies.

    python -X utf8 tools/translate.py [--out ISO] [--no-movies]     build/time_travelers_en.iso (needs unpack.py output)

--no-movies leaves the movies Japanese: for quick rounds while the text is being checked, never for a release.
--only REGEX puts in just the files whose path matches (no movies): to try one change on screen, with its own --out."""
import argparse
import json
from pathlib import Path
import re

import check_rom
import edited_disc
import gametext
import gfx
import insert
import latin
import layout
import marker
import patches

ROOT = Path(__file__).resolve().parents[1]
DATA = Path("work/extract")
WORK = ROOT / "work/build"
ISO = ROOT / "build/time_travelers_en.iso"
TAG = re.compile(r"<(C#[0-9A-Fa-f]+|TIP\d+)>|</(C|TIP)>")


def encode(entry, text, data):
    """The bytes of one row. data: the source file, to see which quote a Lua literal sits in."""
    raw = text.encode("utf8" if entry["form"] == "utf8" else "cp932")
    if entry["form"] == "literal":
        quote = data[entry["offset"] - 1:entry["offset"]]
        if quote not in (b'"', b"'"):
            raise ValueError(f"{entry['id']}: literal without a quote")
        raw = re.sub(rb"(?<!\\)" + re.escape(quote), lambda m: b"\\" + quote, raw)
    return raw


def paged(text, size=5):
    """A phone page of more rows than the screen holds, as several pages. A colour or link open at a break is closed
    there and opened again."""
    rows, out, open_tags = text.split("\n"), [], []
    for start in range(0, len(rows), size):
        part = "\n".join(rows[start:start + size])
        head = "".join(f"<{t}>" for t in open_tags)
        for m in TAG.finditer(part):
            if m[1]:
                open_tags.append(m[1])
            elif open_tags:
                open_tags.pop()
        out.append(head + part + "".join("</C>" if t.startswith("C") else "</TIP>" for t in reversed(open_tags)))
    return out


def english(entry):
    """The string the game gets for a row of script/."""
    text = gametext.compose(entry, entry["en"])
    if marker.group(entry) == "phone_tips_title":
        text = text.replace("$\n", "$")  # the two halves are drawn apart; a break would start the second with a blank row
    return text


def texts(log=None, charts=None):
    """({path: bytes} of every file with text, {id: English as inserted}). log: the EBOOT writes, charts: {path: writes}
    of each flow chart (see insert.direct)."""
    changes, said = {}, {}
    for path in sorted(Path("script").rglob("*.json")):
        bank = json.loads(path.read_bytes())
        for name in [bank["source"], *bank["copies"]]:
            data = (DATA / name).read_bytes()
            rows = []
            for e in bank["entries"]:
                if not marker.group(e):
                    continue
                if marker.unused(e):
                    rows.append((e, e["jp"].encode("cp932")))
                    continue
                said[e["id"]] = e["en"]
                rows.append((e, encode(e, english(e), data)))
            if not rows:
                continue
            table = re.search(r"/ttp/table/(mail|diary|tips)\.bin$", name)
            if table:
                split = [(e, [p.encode("cp932") for p in paged(raw.decode("cp932"))]
                          if marker.group(e) in layout.PAGE else [raw]) for e, raw in rows]
                changes[name] = insert.pages(data, table[1], split)
            else:
                writes = None
                if name == "EBOOT.ELF":
                    writes = log
                elif name.endswith(".flo") and charts is not None:
                    writes = charts.setdefault(name, [])
                changes[name] = insert.rewrite(name, data, rows, writes)
    return changes, said


def files(movies=True, log=None, charts=None):
    """{path: bytes} of everything the English disc changes. log, charts: see texts."""
    changes, said = texts(log, charts)
    patches.code(changes, lambda name: (DATA / name).read_bytes(), said, log)
    for name, data in latin.fonts(DATA).items():
        changes[name] = data
    art = gfx.edits()
    if movies:
        import movie
        art.update({f"umd/{path}": data for path, data in movie.edits().items()})
    clash = art.keys() & changes.keys()
    if clash:
        raise ValueError(f"text and art both change {sorted(clash)[:5]}")
    changes.update(art)
    return changes


def build(output=ISO, movies=True, log=None, charts=None, only=None):
    check_rom.check()
    changes = files(movies, log, charts)
    if only:
        changes = {name: data for name, data in changes.items() if re.search(only, name)}
    WORK.mkdir(parents=True, exist_ok=True)
    print(len(changes), "files changed", flush=True)
    edited_disc.build(DATA, WORK, changes, output)
    print(output)
    return changes


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ISO)
    ap.add_argument("--no-movies", action="store_true")
    ap.add_argument("--only", metavar="REGEX")
    a = ap.parse_args()
    if a.only and a.out == ISO:
        ap.error("--only needs --out: a partial disc must not replace the real one")
    build(a.out, not (a.no_movies or a.only), only=a.only)
