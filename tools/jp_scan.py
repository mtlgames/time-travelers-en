"""Japanese left in the finished text, including what the extractor or the insertion skipped (part of tools/phase7.py).

Scanned as built: every Lua and .qte string literal (comments are not text), every string pool and live pointer of the
banks (cfg.bin, event .pck, chart, scenario, TT Phone calls and tables), and every C string in the program's data
sections, kanji-only ones too. Not scanned: textures and movies (gfx.py, movie.py), lip-sync .pck, .stb animation
scripts and ttp/table/event.bin (schedule numbers).

tools/jp_known.tsv lists every confirmed exception, one row per file and string: file, the string as JSON, why it stays.
The program's rows name the offset too (EBOOT.ELF@hex). A run that is not listed fails, and so does a row that no longer
matches anything."""
import json
from pathlib import Path
import re
import struct

import cfgbin
import text_literals
import text_pools as pools

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "work/extract"
KNOWN = ROOT / "tools/jp_known.tsv"
JAPANESE = re.compile("[ぁ-ヺ一-鿿]")
RUN = re.compile("[ぁ-ヺ一-鿿]{2}|^[ぁ-ヺ一-鿿]+$")  # in program data a single kanji amid other bytes is chance


def split(raw):
    return [s for s in raw.split(b"\0") if s]


def pool(data):
    """Every string of a cfg.bin, referenced or not."""
    start, size = struct.unpack_from("<II", data, 4)
    return split(data[start:start + size])


def strings(name, data):
    """The raw strings of one file."""
    if name.endswith((".lua", ".qte")):
        out = []
        for s in text_literals.lua(data, Path(name)):
            raw = data[s.offset:s.offset + s.size]
            out.append(text_literals.char_bytes(raw) if s.form == "char" else raw)
        return out
    if name.endswith(".cfg.bin"):
        return pool(data)
    if name.endswith(".pck"):
        return [x for _, m in cfgbin.pck_split(data) for x in pool(m[4 + 4 * struct.unpack_from("<H", m, 2)[0]:])]
    if name.endswith(".flo"):
        return [data[s.offset:s.offset + s.size] for s in pools.chart(data)]
    if name.endswith(".scn"):
        return split(data[pools.u32(data, 48):])
    spans = pools.call(data) if "/ttp/call/" in name else pools.phone_table(data, Path(name).stem)
    return [data[s.offset:s.offset + s.size] for s in spans]


def wanted(name):
    if name.endswith((".lua", ".qte", ".cfg.bin", ".flo", ".scn")):
        return True
    if name.endswith(".pck"):
        return "/event/" in name
    return name.endswith(".bin") and "/ttp/" in name and not name.endswith("/table/event.bin")


def program(elf):
    """[(offset, text)] of the C strings with Japanese in the loaded data sections of an ELF."""
    at, = struct.unpack_from("<I", elf, 32)
    size, count = struct.unpack_from("<HH", elf, 46)
    out = []
    for i in range(count):
        _, kind, flags, _, start, length = struct.unpack_from("<6I", elf, at + i * size)
        if kind != 1 or not flags & 2 or flags & 4:  # loaded data: not code, not relocations
            continue
        for chunk in elf[start:start + length].split(b"\0"):
            for code in ("cp932", "utf-8"):
                try:
                    text = chunk.decode(code)
                except UnicodeDecodeError:
                    continue
                if RUN.search(text):
                    out.append((start, text))
                    break
            start += len(chunk) + 1
    return out


def found(changes):
    """{(file, text)} of every Japanese string in the build. changes: {path: bytes} of what the build changed."""
    out = {(f"EBOOT.ELF@{at:06x}", text) for at, text in program(changes["EBOOT.ELF"])}
    for top in ("mem", "sep", "umd"):
        for path in (DATA / top).rglob("*"):
            name = path.relative_to(DATA).as_posix()
            if not path.is_file() or not wanted(name):
                continue
            for raw in strings(name, changes.get(name) or path.read_bytes()):
                text = raw.decode("cp932", "replace")
                if JAPANESE.search(text):
                    out.add((path.name, text))
    return out


def known():
    out = {}
    for line in KNOWN.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            file, text, reason = line.split("\t")
            if not reason.strip():
                raise ValueError(f"jp_known.tsv: {file}: no reason")
            out[file, json.loads(text)] = reason
    return out


def problems(hits, listed):
    return ([f"Japanese left: {file} {text!r}" for file, text in sorted(hits - listed.keys())]
            + [f"jp_known.tsv: {file} {text!r} is not in the build any more" for file, text in sorted(listed.keys() - hits)])
