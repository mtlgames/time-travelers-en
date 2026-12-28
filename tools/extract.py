"""Dump the original script to JSON. Run tools/unpack.py first. Never overwrite a translation."""
import argparse
from collections import Counter
import json
from pathlib import Path
import zlib

from debug.events import candidate_names
from tbl import Table
from text_literals import char_args, char_bytes, executable, lua
from text_pools import bundle, call, chart, config, phone_table, scenario
import unpack

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"


def cp932_table():
    # Generate the Thingy table from the stdlib, putting the canonical byte sequence first.
    codes = [bytes([i]) for i in range(32, 256)] + [b"\t"]
    codes.extend(bytes([x, y]) for x in [*range(129, 160), *range(224, 253)] for y in range(64, 253))
    lines = []
    for code in codes:
        try:
            char = code.decode("cp932")
        except UnicodeDecodeError:
            continue
        if len(char) == 1:
            lines.append((char.encode("cp932") != code, f"{code.hex()}={char}"))
    table = Table(line for _, line in sorted(lines))
    for code in (b"\n", b"\r"):
        table.dec[code] = code.decode()
        table.enc[code.decode()] = code
    return table


JP = cp932_table()


def row(source, b, span, lang):
    start = span.offset
    raw = b[start:start + span.size]
    if span.form in ("nul", "utf8"):
        assert b[start + span.size] == 0
    payload = char_bytes(raw) if span.form == "char" else raw
    codec = JP
    if span.form == "utf8":
        codec = Table(f"{c.encode().hex()}={c}" for c in set(payload.decode("utf8")))
    text, used = codec.decode(payload, length=len(payload))
    encoded = codec.encode(text)
    stored = char_args(encoded) if span.form == "char" else encoded
    if used != len(payload) or stored != raw:
        raise ValueError(f"{source} at {start:#x} failed roundtrip")
    # Config strings can share storage. Scenario options instead share a single pointer.
    key = start if span.ptr is None or span.box == "choice" else span.ptr
    return {
        "id": span.label or f"{source}:{key:06x}",
        "offset": start, "size": span.size, "ptr": span.ptr, "form": span.form,
        "jp": text, lang: "", "max": span.limit, "box": span.box,
        "status": "data" if span.data else "todo", "notes": span.note,
    }


def banks(root, lang="en"):
    """One document per source, with copies listed relative to the unpack root."""
    def document(path, spans, copies=(), shared_from=0):
        data = path.read_bytes()
        for copy in copies:
            assert data[shared_from:] == copy.read_bytes()[shared_from:], copy
        entries = [row(path.name, data, s, lang) for s in spans]
        return {"source": path.relative_to(root).as_posix(),
                "copies": [p.relative_to(root).as_posix() for p in copies], "entries": entries}

    mem = root / "mem/psp"
    names = {zlib.crc32(n.encode()): n for n in sorted(candidate_names(root))}
    copies = {p.name: p for p in root.glob("sep/*/psp/txt/event/pck/*.pck")}
    for p in sorted(mem.glob("txt/event/pck/*.pck")):
        yield "event/" + p.stem, document(p, bundle(p.read_bytes(), names, p.stem), [copies.pop(p.name)])
    assert not copies
    for p in sorted(mem.glob("txt/*/*.bin")):
        group = p.parent.name
        box = "tip_title" if p.name.startswith("Tip_List") else group
        yield f"{group}/{p.stem}", document(p, config(p.read_bytes(), box))

    script = mem / "script"
    flow = script / "tt1.flo"
    scn = script / "tt1.scn"
    yield "chart", document(flow, chart(flow.read_bytes()))
    yield "scenario", document(scn, scenario(scn.read_bytes()), sorted(script.glob("tt1_*.scn")), 0x15B)

    phone = root / "sep/TTP/psp/ttp"
    for p in sorted(phone.glob("call/*.bin")):
        yield "call/" + p.stem, document(p, call(p.read_bytes()))
    for name in ("mail", "diary", "tips"):
        p = phone / "table" / (name + ".bin")
        yield "phone/" + name, document(p, phone_table(p.read_bytes(), name))

    for ext in ("lua", "qte"):
        files = {}
        for directory in ("mem", "sep"):
            for p in sorted((root / directory).rglob("*." + ext)):
                files.setdefault(p.name, []).append(p)
        for paths in files.values():
            p, *duplicates = paths
            doc = document(p, lua(p.read_bytes(), p), duplicates)
            if doc["entries"]:
                yield f"{ext}/{p.stem}", doc

    elf = root / "EBOOT.ELF"
    yield "system", document(elf, executable(elf.read_bytes()))


def collect(root, lang="en"):
    docs, ids = {}, set()
    for name, doc in banks(root, lang):
        assert name not in docs
        docs[name] = doc
        for entry in doc["entries"]:
            key = entry["id"]
            if key in ids:
                raise ValueError(f"duplicate id {key}")
            ids.add(key)
    return docs


def dump(docs, dest):
    written = 0
    for name, doc in docs.items():
        path = dest / (name + ".json")
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("x", encoding="utf8", newline="\n") as out:
                json.dump(doc, out, indent=1, ensure_ascii=False)
                out.write("\n")
            written += 1
    return written


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lang", default="en")
    parser.add_argument("--out", type=Path, default=SCRIPT)
    args = parser.parse_args()
    if not args.lang.isalpha() or not 2 <= len(args.lang) <= 3 or args.lang in {"jp", "id", "max", "ptr", "box"}:
        parser.error("use a target language code like en")
    documents = collect(Path(unpack.OUT), args.lang)
    counts = Counter(r["status"] for doc in documents.values() for r in doc["entries"])
    print(f"{len(documents)} banks, {dict(counts)}, {dump(documents, args.out)} new files")
