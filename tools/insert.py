"""Insert encoded text by reference, never by the original string's value."""
import struct
from pathlib import Path

import cfgbin
import text_pools as pools
from text_literals import char_args
from text_pools import u32


def put(buf, at, n):
    struct.pack_into("<I", buf, at, n)


def config(data, edits, base=0):
    start = u32(data, 4)
    out = bytearray(data[:start])
    strings = {}
    for key, pos, fields in cfgbin.fields(data):
        for i, (kind, value) in enumerate(fields):
            if kind or value == -1:
                continue
            ptr = pos + 4 * i
            raw = (edits[base + ptr] if key == 0x58ECE6D7
                   else cfgbin.string(data, start, value))
            if raw not in strings:
                strings[raw] = len(out) - start
                out.extend(raw + b"\0")
            put(out, ptr, strings[raw])
    put(out, 8, len(out) - start)
    put(out, 12, len(strings))
    out.extend(b"\xff" * (-len(out) % 16))
    return bytes(out)


def bundle(data, edits):
    out = bytearray(data[:4 + 12 * u32(data, 0)])
    for i, (_, member) in enumerate(cfgbin.pck_split(data)):
        row = 8 + 12 * i
        header = 4 + 4 * struct.unpack_from("<H", member, 2)[0]
        start = u32(data, row) + header
        new = member[:header] + config(member[header:], edits, start)
        put(out, row, len(out))
        put(out, row + 4, len(new))
        out.extend(new)
    return bytes(out)


def scenario(data, rows):
    out = bytearray(data[:u32(data, 48)])
    for i, box in enumerate(("choice", "ending", "hint")):
        start = len(out)
        put(out, 48 + 4 * i, start)
        seen = set()
        for entry, raw in rows:
            if entry["box"] != box:
                continue
            ptr = entry["ptr"]
            if ptr not in seen:
                put(out, ptr, len(out) - start)
                seen.add(ptr)
            out.extend(raw + b"\0")
    return bytes(out)


def phone(data, rows, call):
    out = bytearray(data[:min(e["offset"] for e, _ in rows)])
    for entry, raw in rows:
        put(out, entry["ptr"], len(out))
        out.extend(raw + b"\0")
    if call:
        out.extend(bytes(-len(out) % 16))
    return bytes(out)


def direct(data, rows):
    out = bytearray(data)
    for entry, raw in sorted(rows, key=lambda r: -r[0]["offset"]):
        if entry["status"] == "data":
            continue
        at = entry["offset"]
        if entry["max"] is not None and len(raw) > entry["max"]:
            raise ValueError(f"{entry['id']}: {len(raw)} bytes, max {entry['max']}")
        if entry["form"] == "char":
            raw = char_args(raw)
        if entry["form"] in ("char", "literal"):
            out[at:at + entry["size"]] = raw
        else:
            out[at:at + len(raw) + 1] = raw + b"\0"
    return bytes(out)


def rewrite(path, data, rows):
    """Rewalk every pointer table and verify every edited reference, including aliases."""
    file = Path(path)
    if file.suffix == ".pck":
        out = bundle(data, {e["ptr"]: r for e, r in rows})
        spans = pools.bundle(out, {}, file.stem)
    elif file.suffix == ".scn":
        out = scenario(data, rows)
        spans = pools.scenario(out)
    elif file.suffix == ".bin" and "/ttp/" in path:
        call = "/call/" in path
        out = phone(data, rows, call)
        spans = pools.call(out) if call else pools.phone_table(out, file.stem)
    elif file.suffix == ".bin":
        out = config(data, {e["ptr"]: r for e, r in rows})
        spans = pools.config(out, "cfg")
    elif file.suffix == ".flo":
        out = direct(data, rows)
        spans = pools.chart(out)
    else:
        return direct(data, rows)
    expected = [(e["ptr"], r) for e, r in rows]
    actual = [(s.ptr, out[s.offset:s.offset + s.size]) for s in spans]
    if file.suffix == ".pck":
        expected = [r for _, r in expected]
        actual = [r for _, r in actual]
    if expected != actual:
        raise ValueError(f"{path}: inserted references differ")
    return out
