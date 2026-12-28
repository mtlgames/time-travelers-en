"""FNTP01 proportional Latin repertoire for Level-5 XPCK fonts."""
import struct

from level5 import decompress, xpck

# Five-bit rows for punctuation absent from both normal faces. Drawn here at 2x.
PUNCT = {
    "$": [4, 15, 20, 14, 5, 30, 4], "&": [12, 18, 20, 8, 21, 18, 13],
    "'": [2, 2, 4], "+": [0, 4, 4, 31, 4, 4], ",": [0, 0, 0, 0, 0, 2, 2, 4],
    ";": [0, 2, 2, 0, 0, 2, 2, 4], "@": [14, 17, 23, 21, 23, 16, 14],
    "^": [4, 10, 17], chr(96): [4, 2], "{": [3, 4, 4, 8, 4, 4, 3],
    "|": [4] * 7, "}": [24, 4, 4, 2, 4, 4, 24], "~": [0, 0, 0, 9, 22],
}
ASCII = range(32, 127)


def raw(data):
    return struct.pack("<I", len(data) << 3) + data + bytes(-len(data) % 4)


def tables(d):
    sizes, main, ruby = [decompress(d[4 * struct.unpack_from("<H", d, at)[0]:]) for at in (28, 32, 36)]
    return ([sizes[i:i + 4] for i in range(0, len(sizes), 4)],
            {c: (w, x, y) for c, w, x, y in struct.iter_unpack("<4H", main)}, ruby)


def unpack_page(d):
    assert struct.unpack_from("<H", d, 16)[0] == 512 and d[13] == 4
    a, _, b, _ = struct.unpack_from("<4I", d, 64)
    lut, tiles = decompress(d[88 + a:]), decompress(d[88 + b:])
    return bytearray(lut), bytearray(tiles)


def samples(page, x, y, w, h):
    lut, tiles = page
    for j in range(y, y + h):
        row = bytearray()
        for i in range(x, x + w):
            pos = j // 8 * 2048 + i // 32 * 128 + j % 8 * 16 + i % 32 // 2
            tile = struct.unpack_from("<h", lut, pos // 32 * 2)[0]
            val = tiles[tile * 32 + pos % 32] if tile >= 0 else 0
            row.append(val >> (i % 2 * 4) & 15)
        yield row


def donor(root):
    glyphs = {}
    for face in ("nrm_main", "nrm_sub"):
        files = dict(xpck((root / f"umd/psp/fnt/{face}.xf").read_bytes()))
        sizes, main, _ = tables(files["FNT.bin"])
        pages = [unpack_page(files[f"{i:03}.xi"]) for i in range(2)]
        for c in ASCII:
            if c in main and c not in glyphs:
                a, x, y = main[c]
                left, top, w, h = struct.unpack("<bbBB", sizes[a & 1023])
                glyphs[c] = left, top, a >> 10, list(samples(pages[x & 15], x >> 4, y >> 2, w, h))
    for c in ASCII:
        if c in glyphs:
            continue
        pattern = PUNCT[chr(c)]
        used = [i for i in range(5) if any(v >> i & 1 for v in pattern)]
        rows = [bytes(15 if v >> k & 1 else 0 for k in range(max(used), min(used)-1, -1)
                      for _ in range(2)) for v in pattern for _ in range(2)]
        glyphs[c] = 0, 4, len(rows[0]) + 1, rows
    return glyphs


def extend_page(d, rows):
    lut, tiles = unpack_page(d)
    assert len(lut) // 16 + len(rows) <= 512
    for y in range(0, len(rows), 8):
        for x in range(0, 512, 32):
            block = bytes(row[i] | row[i + 1] << 4 for row in rows[y:y + 8] for i in range(x, x + 32, 2))
            for k in range(0, 128, 32):
                lut.extend(struct.pack("<h", len(tiles) // 32))
                tiles.extend(block[k:k + 32])
    header = bytearray(d[:124])
    struct.pack_into("<H", header, 18, len(lut) // 16)
    a, b = raw(lut), raw(tiles)
    struct.pack_into("<4I", header, 64, 36, len(a), 36 + len(a), len(b))
    return bytes(header + a + b)


def repack(data, parts):
    start = 4 * struct.unpack_from("<H", data, 10)[0]
    out = bytearray(data[:start])
    for i in sorted(range(len(parts)), key=lambda j: struct.unpack_from("<H", data, 26 + 12*j)[0]):
        blob = parts[i]
        offset, size = (len(out) - start) // 4, len(blob)
        struct.pack_into("<HHBB", out, 26 + 12*i, offset & 65535, size & 65535, offset >> 16, size >> 16)
        out.extend(blob + bytes(4 - len(blob) % 4))
    struct.pack_into("<I", out, 16, (len(out) - start) // 4)
    assert [b for _, b in xpck(out)] == parts
    return bytes(out)


def complete(data, glyphs):
    files = dict(xpck(data))
    font = files["FNT.bin"]
    sizes, main, ruby = tables(font)
    page = font[8] - 1
    name = f"{page:03}.xi"
    y0 = len(unpack_page(files[name])[0]) // 16
    rows = []
    x = y = bottom = 0
    for c in ASCII:
        if c in main:
            continue
        left, top, advance, pixels = glyphs[c]
        w, h = len(pixels[0]) if pixels else 0, len(pixels)
        if x + w >= 512:
            x, y = 0, bottom
        bottom = max(bottom, y + h + 1)
        while len(rows) < bottom:
            rows.extend(bytearray(512) for _ in range(8))
        for j, line in enumerate(pixels):
            rows[y + j][x:x+w] = line
        size = struct.pack("<bbBB", left, top, w, h)
        if size not in sizes:
            sizes.append(size)
        main[c] = advance << 10 | sizes.index(size), x << 4 | page, (y0 + y) << 2
        x += w + 1
    # ASCII < starts a command in the message parser. Use its CP932 wide alias for literal ink.
    for c in "<>":
        main[ord(c) + 0xfee0] = main[ord(c)]
    out = bytearray(font[:40])
    records = b"".join(struct.pack("<4H", c, *main[c]) for c in sorted(main))
    for i, (n, blob) in enumerate([(len(sizes), b"".join(sizes)), (len(main), records), (len(ruby)//8, ruby)]):
        struct.pack_into("<HH", out, 28 + 4*i, len(out)//4, n)
        out.extend(raw(blob))
    files[name] = extend_page(files[name], rows)
    check = unpack_page(files[name])
    for c in ASCII:
        a, pos, line = main[c]
        if (pos & 15) == page and line >> 2 >= y0:
            w, h = sizes[a & 1023][2:]
            if list(samples(check, pos >> 4, line >> 2, w, h)) != glyphs[c][3]:
                raise ValueError(f"font pixel mismatch: {chr(c)}")
    files["FNT.bin"] = bytes(out)
    assert tables(out) == (sizes, main, ruby)
    return repack(data, list(files.values()))


def fonts(root):
    glyphs = donor(root)
    return {p.relative_to(root).as_posix(): complete(p.read_bytes(), glyphs)
            for p in root.glob("*/psp/fnt/*.xf") if p.stem != "dbg"}
