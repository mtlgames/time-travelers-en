"""Walk the original PSP text tables. Positions are byte offsets in the unpacked file."""
from collections import defaultdict
from dataclasses import dataclass
import struct

import cfgbin


@dataclass
class Span:
    offset: int
    size: int
    box: str
    ptr: int | None = None
    limit: int | None = None
    note: str = ""
    label: str = ""
    form: str = "nul"
    data: bool = False


def u32(b, pos):
    return struct.unpack_from("<I", b, pos)[0]


def pool(b, start, end, pointers):
    """Require an exact partition, including one terminator per string, even for empty strings."""
    cursor = start
    for address in sorted(pointers):
        if address != cursor:
            raise ValueError(f"gap or interior pointer in pool at {start:#x}: expected {cursor:#x}, got {address:#x}")
        cursor = b.index(0, address, end) + 1
    if cursor != end:
        raise ValueError(f"uncovered bytes {cursor:#x}..{end:#x}")


def config(b, box, base=0, event=""):
    start, size, count = struct.unpack_from("<III", b, 4)
    metadata = {0x3B2B78DA: "timestamp", 0x4B14CA07: "author", 0x934CAFCE: "machine"}
    entries, refs, info = [], set(), set()
    for key, pos, values in cfgbin.fields(b):
        for i, (kind, value) in enumerate(values):
            if kind or value == -1:
                continue
            at = start + value
            refs.add(at)
            if key in metadata:
                info.add(key)
                assert b[at:b.index(0, at)].isascii()
                continue
            assert key == 0x58ECE6D7 and i == 2
            name = f"{event}:{len(entries)}" if event else ""
            entries.append(Span(base + at, b.index(0, at) - at, box, base + pos + i * 4, label=name))
    assert info == metadata.keys() and len(refs) == count
    pool(b, start, start + size, refs)
    return entries


def bundle(b, names, chapter):
    for i in range(u32(b, 0)):
        key, off, size = struct.unpack_from("<III", b, 4 + 12 * i)
        version, count = struct.unpack_from("<HH", b, off)
        assert version == 100
        start = off + 4 + count * 4
        name = names.get(key, f"{chapter}_?{key:08x}")
        yield from config(b[start:off + size], "event", start, name)


def chart(b):
    count, start, end = struct.unpack_from("<III", b, 12)
    assert end == len(b) == start + count * 512
    for off in range(start, end, 512):
        # Only the first C string is a title. Bytes beyond its NUL contain stale editor memory.
        length = b.index(0, off, off + 92) - off
        if length:
            event = b[off + 92:b.index(0, off + 92, off + 126)].decode("ascii")
            yield Span(off, length, "chart", limit=91, note=event)


def scenario(b):
    """Walk variable-sized nodes and all branch lists, then reconcile the three packed pools."""
    count = u32(b, 24)
    names, choices, titles, hints = struct.unpack_from("<4I", b, 44)
    assert b[:4] == b"SCN\0" and names + count * 36 == choices
    pos = 0x26C7
    assert u32(b, pos - 8) == u32(b, pos - 4) == count
    pools = {choices: [], titles: [], hints: []}
    for i in range(count):
        index, kind = struct.unpack_from("<HI", b, pos)
        name = names + i * 36
        assert index == i == struct.unpack_from("<H", b, name + 34)[0]
        event = b[name:b.index(0, name, name + 34)].decode("ascii")
        if kind == 1:
            # One relative pointer to a group. A timeout branch has no visible caption.
            ref = pos + 14
            at = choices + u32(b, ref)
            for j in range(b[pos + 9]):
                size = b.index(0, at, titles) - at
                pools[choices].append(Span(at, size, "choice", ref, note=f"{event} option {j + 1}"))
                at += size + 1
        elif kind == 4:
            for start, ref, box in [(titles, pos + 10, "ending"), (hints, pos + 14, "hint")]:
                at = start + u32(b, ref)
                pools[start].append(Span(at, b.index(0, at) - at, box, ref, note=event))
        pos += {0: 6, 1: 18, 2: 12, 4: 18}[kind]
        n = u32(b, pos)
        assert n == u32(b, pos + 4)
        pos += 8
        for _ in range(n):
            pos += 4
            for stride in (8, 4, 4):
                length = u32(b, pos)
                assert length == u32(b, pos + 4)
                pos += 8 + length * stride
    assert pos == names
    for start, end in [(choices, titles), (titles, hints), (hints, len(b))]:
        pool(b, start, end, [s.offset for s in pools[start]])
        yield from pools[start]


def phone_strings(b, start, end, refs):
    by_address = defaultdict(list)
    for ptr, box in refs:
        by_address[u32(b, ptr)].append((ptr, box))
    pool(b, start, end, by_address)
    for at in sorted(by_address):
        for ptr, box in by_address[at]:
            yield Span(at, b.index(0, at) - at, "phone_" + box, ptr)


def call(b):
    assert b[:8] == b"TTP_CAL\0" and u32(b, 12) == 32
    # Segment directory -> commands -> subtitle and response records -> packed strings.
    cmd = (32 + 8 * u32(b, 8) + 15) & ~15
    first = cmd
    for seg in range(32, 32 + 8 * u32(b, 8), 8):
        assert u32(b, seg + 4) == cmd
        cmd += (u32(b, seg) >> 16) * 16
    sub, reply = cmd, u32(b, first + 12)
    for off in range(first, cmd, 16):
        n, m, a, r = struct.unpack_from("<4I", b, off)
        assert (a, r) == (sub, reply)
        sub += 16 * n
        reply += 16 * m
    assert sub == u32(b, first + 12)
    refs = [(off, "call" if off < sub else "response")
            for off in range(cmd, reply, 16) if u32(b, off)]
    end = len(b.rstrip(b"\0")) + 1
    assert end <= len(b) and len(b) - end < 16
    yield from phone_strings(b, reply, end, refs)


def phone_table(b, kind):
    assert b[:8] == {"tips": b"TTP_TIPS", "mail": b"TTP_MAIL", "diary": b"TTP_DIAR"}[kind]
    assert u32(b, 12) == 16
    rows = range(16, 16 + 32 * u32(b, 8), 32)
    field = 12 if kind == "tips" else 4
    start = u32(b, 16 + field)
    pages = rows.stop
    answers = u32(b, 28) if kind == "mail" else start
    refs = []
    for row in rows:
        refs.append((row + field, kind + "_title"))
        assert u32(b, row + field + 4) == pages
        if kind == "mail":
            assert u32(b, row + 12) == answers
            answers += 8 * (u32(b, row) >> 16)
            pages = u32(b, row + 40) if row != rows[-1] else u32(b, 28)
        else:
            pages += 4 * u32(b, row if kind == "tips" else row + 12)
    assert answers == start and rows.stop <= pages <= start
    refs.extend((ptr, kind) for ptr in range(rows.stop, pages, 4))
    refs.extend((ptr, "mail_reply") for ptr in range(pages, start, 8))
    yield from phone_strings(b, start, len(b), refs)
