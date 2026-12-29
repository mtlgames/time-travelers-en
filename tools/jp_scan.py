"""Japanese left in the finished text, including what the extractor or the insertion skipped (part of tools/phase7.py).

Scanned as built: every Lua and .qte string literal (comments are not text), every string pool and live pointer of the
banks (cfg.bin, event .pck, chart, scenario, TT Phone calls and tables), and every C string in the program's data
sections, kanji-only ones too. Not scanned: textures and movies (gfx.py, movie.py), lip-sync .pck, .stb animation
scripts and ttp/table/event.bin (schedule numbers).

tools/jp_known.tsv lists every confirmed exception, one row per occurrence: file (its path in the archives), where in it
(the field, pointer, record or line that uses the string), the string as JSON, why it stays. A second use of the same
text is another occurrence. An occurrence that is not listed fails, and so does a row that no longer matches."""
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


def config(data):
    """[(where, string)] of a cfg.bin: every field that uses a string, then the strings of the pool no field uses."""
    start, = struct.unpack_from("<I", data, 4)
    out, used = [], set()
    for _, pos, values in cfgbin.fields(data):
        for i, (kind, value) in enumerate(values):
            if kind == 0 and value != -1:
                used.add(cfgbin.string(data, start, value))
                out.append((f"field {pos + 4 * i:#x}", cfgbin.string(data, start, value)))
    return out + [(f"unused {i}", raw) for i, raw in enumerate(pool(data)) if raw not in used]


def strings(name, data):
    """[(where, raw string)] of one file."""
    if name.endswith((".lua", ".qte")):
        out, on_line = [], {}
        for s in text_literals.lua(data, Path(name)):
            raw = data[s.offset:s.offset + s.size]
            line = data.count(b"\n", 0, s.offset) + 1
            on_line[line] = on_line.get(line, 0) + 1
            out.append((f"line {line} string {on_line[line]}",
                        text_literals.char_bytes(raw) if s.form == "char" else raw))
        return out
    if name.endswith(".cfg.bin"):
        return config(data)
    if name.endswith(".pck"):
        return [(f"{key:08x} {where}", raw) for key, m in cfgbin.pck_split(data)
                for where, raw in config(m[4 + 4 * struct.unpack_from("<H", m, 2)[0]:])]
    if name.endswith(".flo"):
        first = pools.u32(data, 16)
        return [(f"record {(s.offset - first) // 512}", data[s.offset:s.offset + s.size]) for s in pools.chart(data)]
    if name.endswith(".scn"):
        spans = pools.scenario(data)
    else:
        spans = pools.call(data) if "/ttp/call/" in name else pools.phone_table(data, Path(name).stem)
    out, uses = [], {}
    for s in spans:
        uses[s.ptr] = uses.get(s.ptr, 0) + 1  # one pointer leads to a whole group of choices
        out.append((f"pointer {s.ptr:#x} string {uses[s.ptr]}", data[s.offset:s.offset + s.size]))
    return out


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
    """{(file, where, text)} of every use of a Japanese string in the build. changes: {path: bytes} of what the build
    changed."""
    out = {("EBOOT.ELF", f"{at:#x}", text) for at, text in program(changes["EBOOT.ELF"])}
    for top in ("mem", "sep", "umd"):
        for path in (DATA / top).rglob("*"):
            name = path.relative_to(DATA).as_posix()
            if path.is_file() and wanted(name):
                out |= occurrences(name, changes.get(name) or path.read_bytes())
    return out


def occurrences(name, data):
    """{(file, where, text)} of the Japanese one file uses."""
    out = set()
    for where, raw in strings(name, data):
        text = raw.decode("cp932", "replace")
        if JAPANESE.search(text):
            out.add((name, where, text))
    return out


def known():
    out = {}
    for line in KNOWN.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            file, where, text, reason = line.split("\t")
            if not reason.strip():
                raise ValueError(f"jp_known.tsv: {file} {where}: no reason")
            out[file, where, json.loads(text)] = reason
    return out


def problems(hits, listed):
    return ([f"Japanese left: {file} {where} {text!r}" for file, where, text in sorted(hits - listed.keys())]
            + [f"jp_known.tsv: {file} {where} {text!r} is not in the build any more"
               for file, where, text in sorted(listed.keys() - hits)])


if __name__ == "__main__":
    import sys
    import patches
    import translate
    sys.stdout.reconfigure(encoding="utf-8")
    changes, said = translate.texts()
    patches.code(changes, lambda name: (translate.DATA / name).read_bytes(), said)
    bad = problems(found(changes), known())
    if bad:
        print("\n".join(bad[:50]))
        sys.exit(f"jp_scan: {len(bad)} problems")
    print(f"jp_scan ok ({len(known())} known exceptions)")
