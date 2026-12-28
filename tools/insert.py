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


def pages(data, kind, rows):
    """A TT Phone table (mail, diary or tips) with each page's text given as a list: one string, or several when the
    English needs more pages. rows: [(entry, [bytes])]. Titles and replies take one string."""
    text = {e["ptr"]: parts for e, parts in rows}
    count = u32(data, 8)
    records = [list(struct.unpack_from("<8I", data, 16 + 32 * i)) for i in range(count)]
    start = 16 + 32 * count
    lists, at = [], []
    title, listing = (3, 4) if kind == "tips" else (1, 2)
    for i, r in enumerate(records):
        if kind == "mail":
            end = records[i + 1][listing] if i + 1 < count else records[0][3]
            n = (end - r[listing]) // 4
        else:
            n = r[0] if kind == "tips" else r[3]
        lists.append([part for p in range(r[listing], r[listing] + 4 * n, 4) for part in text[p]])
        at.append(16 + 32 * i + 4 * title)
    page_start, pos = start, []
    for i, parts in enumerate(lists):
        pos.append(page_start)
        page_start += 4 * len(parts)
    answers_old = [(records[i][3], records[i][0] >> 16) for i in range(count)] if kind == "mail" else []
    answer_bytes = bytearray()
    answer_ptrs = []
    for i, (old, n) in enumerate(answers_old):
        records[i][3] = page_start + len(answer_bytes)
        for k in range(n):
            answer_ptrs.append((page_start + len(answer_bytes), old + 8 * k))
            answer_bytes += data[old + 8 * k:old + 8 * k + 8]
    out = bytearray(data[:16])
    for i, (r, parts) in enumerate(zip(records, lists)):
        r[listing] = pos[i]
        if kind == "tips":
            r[0] = len(parts)
        elif kind == "diary":
            r[3] = len(parts)
        else:
            if len(parts) > 0xFFFF:
                raise ValueError("too many mail pages")
            r[0] = r[0] & 0xFFFF0000 | len(parts)
        out += struct.pack("<8I", *r)
    out += bytes(4 * sum(map(len, lists))) + answer_bytes

    def add(where, raw):
        put(out, where, len(out))
        out.extend(raw + b"\0")

    for i, parts in enumerate(lists):
        (only,) = text[at[i]]
        add(at[i], only)
    for i, parts in enumerate(lists):
        for k, raw in enumerate(parts):
            add(pos[i] + 4 * k, raw)
    for new, old in answer_ptrs:
        (only,) = text[old]
        add(new, only)
    want = [raw for i in range(count) for raw in text[at[i]]]
    spans = list(pools.phone_table(bytes(out), kind))
    got = [bytes(out[s.offset:s.offset + s.size]) for s in spans]
    wanted = sorted(want + [p for parts in lists for p in parts] + [text[old][0] for _, old in answer_ptrs])
    if sorted(got) != wanted:
        raise ValueError(f"{kind}: inserted pages differ")
    return bytes(out)


def direct(data, rows, log=None):
    """Writes in place. A C string's old tail is cleared: no Japanese stays behind the new NUL.
    log: each write is added as (offset, original bytes, new bytes, id)."""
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
            new = (raw + b"\0").ljust(data.index(0, at) + 1 - at, b"\0")
            out[at:at + len(new)] = new
            if log is not None:
                log.append((at, data[at:at + len(new)], new, entry["id"]))
    return bytes(out)


def rewrite(path, data, rows, log=None):
    """Rewalk every pointer table and verify every edited reference, including aliases.
    log: for the files written in place (the program, the chart), see direct."""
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
        out = direct(data, rows, log)
        spans = pools.chart(out)
    else:
        return direct(data, rows, log)
    expected = [(e["ptr"], r) for e, r in rows]
    actual = [(s.ptr, out[s.offset:s.offset + s.size]) for s in spans]
    if file.suffix == ".pck":
        expected = [r for _, r in expected]
        actual = [r for _, r in actual]
    if expected != actual:
        raise ValueError(f"{path}: inserted references differ")
    return out
