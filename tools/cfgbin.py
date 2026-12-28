"""Level-5 cfg.bin and the `.pck` bundles of them.

cfg.bin: u32 entry count, string table offset, string table length, string count; then entries (u32 key hash, u8 value
count, 2 bits of type per value, padding to 4, i32 values; type 0 = string offset, 1 = int, 2 = float); the string
table; optionally a key-name table (16-aligned). .pck: u32 count, then (u32 hash, offset, size) rows, then the files.
"""
import struct


def pck_split(data):
    """[(hash, bytes)] of a .pck."""
    (count,) = struct.unpack_from("<I", data, 0)
    rows = [struct.unpack_from("<III", data, 4 + 12 * i) for i in range(count)]
    return [(h, data[o:o + s]) for h, o, s in rows]


def parse(data):
    """-> (entries, strings_offset, strings_length). An entry is (hash, [(type, value)])."""
    count, so, sl, _ = struct.unpack_from("<4I", data, 0)
    pos, entries = 16, []
    for _ in range(count):
        (h,) = struct.unpack_from("<I", data, pos)
        n = data[pos + 4]
        types = data[pos + 5:pos + 5 + (n + 3) // 4]
        pos = (pos + 5 + len(types) + 3) & ~3
        values = struct.unpack_from(f"<{n}i", data, pos)
        pos += 4 * n
        entries.append((h, [((types[j // 4] >> 2 * (j % 4)) & 3, v) for j, v in enumerate(values)]))
    return entries, so, sl


def string(data, strings_offset, offset):
    start = strings_offset + offset
    return data[start:data.index(0, start)]
