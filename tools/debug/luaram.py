"""Read and set Lua variables of the running game (Lua 5.1, 32-bit, double numbers), without touching the disc.

A name is a string object in RAM; a table entry is 32 bytes: value (8), its type (4), 4, key pointer (4), 4, key type (4),
next (4). Globals and table fields look alike, so find() lists every entry with that key:

    luaram.find(game, "_TTP_DEBUG") -> [(address, type, value)]
    luaram.put(game, "_TTP_DEBUG", True[, only=lambda type, value: ...]) -> how many entries were changed

Types: 0 nil, 1 boolean, 3 number, 4 string, 5 table, 6 function, 7 userdata."""
from pathlib import Path
import struct
import sys

sys.path.append(str(Path(__file__).resolve().parent))
import warp  # noqa: E402

BOOLEAN, NUMBER, STRING = 1, 3, 4


def strings(ram, name):
    """Addresses of the string objects holding NAME: header of 16 bytes (type 4 at +4, length at +12), then the bytes."""
    raw, out, at = name.encode() + b"\0", [], 0
    while (at := ram.find(raw, at)) >= 0:
        if at >= 16 and ram[at - 12] == STRING and struct.unpack_from("<I", ram, at - 4)[0] == len(raw) - 1:
            out.append(warp.RAM + at - 16)
        at += 1
    return out


def entries(ram, name):
    out = []
    for key in strings(ram, name):
        raw, at = struct.pack("<I", key), 0
        while (at := ram.find(raw, at)) >= 0:
            if at % 4 == 0 and at >= 16 and struct.unpack_from("<I", ram, at + 8)[0] == STRING:
                kind, = struct.unpack_from("<I", ram, at - 8)
                if kind <= 8:
                    value = {BOOLEAN: lambda: bool(ram[at - 16]),
                             NUMBER: lambda: struct.unpack_from("<d", ram, at - 16)[0]}.get(
                                 kind, lambda: struct.unpack_from("<I", ram, at - 16)[0])()
                    out.append((warp.RAM + at - 16, kind, value))
            at += 1
    return out


def find(game, name):
    return entries(game.ram(), name)


def put(game, name, value, only=lambda kind, old: True):
    kind = BOOLEAN if isinstance(value, bool) else NUMBER
    raw = struct.pack("<II", value, 0) if kind == BOOLEAN else struct.pack("<d", value)
    done = 0
    for address, old_kind, old in find(game, name):
        if old_kind in (0, BOOLEAN, NUMBER) and only(old_kind, old):
            game.write(address, raw + struct.pack("<I", kind))
            done += 1
    return done
