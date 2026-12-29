"""FNTP01 proportional Latin repertoire for Level-5 XPCK fonts."""
from pathlib import Path
import struct

from PIL import Image, ImageDraw, ImageFont

from level5 import _huff8, compress, decompress, xpck

ASCII = range(32, 127)
FIRA, BASELINE = Path(__file__).resolve().parents[1] / "fonts/FiraSans-Medium.ttf", 16


def drawn(c):
    """A glyph no face of the game has, from Fira Sans at the size of the normal face, in its 16 shades."""
    font = ImageFont.truetype(str(FIRA), 17)
    cell = Image.new("L", (32, 32))
    ImageDraw.Draw(cell).text((4, BASELINE), c, font=font, fill=255, anchor="ls")
    x0, y0, x1, y1 = cell.getbbox()
    pixels = cell.load()
    return 0, y0, x1 - x0 + 1, [bytes(pixels[x, y] >> 4 for x in range(x0, x1)) for y in range(y0, y1)]


def composed(glyphs):
    """The apostrophe is one stroke of the quotation mark, the semicolon a colon's upper dot over a comma."""
    _, top, _, rows = glyphs[ord('"')]
    glyphs[ord("'")] = 1, top, 5, [row[:2] for row in rows]
    _, top, _, colon = glyphs[ord(":")]
    _, low, _, comma = glyphs[ord(",")]
    wide = len(comma[0])
    rows = [row.ljust(wide, b"\0")[:wide] for row in colon[:3]] + [bytes(wide)] * (low - top - 3) + comma
    glyphs[ord(";")] = 0, top, 5, rows


def raw(data):
    return struct.pack("<I", len(data) << 3) + data + bytes(-len(data) % 4)


def packed(data):
    """Smallest of raw, LZ10 and Huffman-8, padded to 4 bytes."""
    lz = compress(data)
    h = _huff8(data)
    block = h if h and len(h) < len(lz) else lz
    if decompress(block) != data:
        raise ValueError("font compression round trip failed")
    return block + bytes(-len(block) % 4)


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
    for face in ("umd/psp/fnt/nrm_main", "umd/psp/fnt/nrm_sub", "mem/psp/fnt/staffroll"):
        files = dict(xpck((root / f"{face}.xf").read_bytes()))
        sizes, main, _ = tables(files["FNT.bin"])
        pages = [unpack_page(files[name]) for name in sorted(files) if name.endswith(".xi")]
        for c in ASCII:
            if c in main and c not in glyphs:
                a, x, y = main[c]
                left, top, w, h = struct.unpack("<bbBB", sizes[a & 1023])
                glyphs[c] = left, top, a >> 10, list(samples(pages[x & 15], x >> 4, y >> 2, w, h))
    composed(glyphs)
    return glyphs | {c: drawn(chr(c)) for c in ASCII if c not in glyphs}


def extend_page(d, rows, pack=True):
    lut, tiles = unpack_page(d)
    assert len(lut) // 16 + len(rows) <= 512
    for y in range(0, len(rows), 8):
        for x in range(0, 512, 32):
            block = bytes(row[i] | row[i + 1] << 4 for row in rows[y:y + 8] for i in range(x, x + 32, 2))
            for k in range(0, 128, 32):
                tile = block[k:k + 32]
                if pack and not any(tile):
                    lut.extend(struct.pack("<h", -1))
                else:
                    lut.extend(struct.pack("<h", len(tiles) // 32))
                    tiles.extend(tile)
    header = bytearray(d[:124])
    struct.pack_into("<H", header, 18, len(lut) // 16)
    enc = packed if pack else raw
    a, b = enc(bytes(lut)), enc(bytes(tiles))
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


def complete(data, glyphs, resize=False, pack=True):
    """resize: the few Latin glyphs the face has are made for its larger Japanese; take the normal size for all."""
    files = dict(xpck(data))
    font = files["FNT.bin"]
    sizes, main, ruby = tables(font)
    if resize:
        main = {c: glyph for c, glyph in main.items() if c not in ASCII}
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
    enc = packed if pack else raw
    for i, (n, blob) in enumerate([(len(sizes), b"".join(sizes)), (len(main), records), (len(ruby)//8, ruby)]):
        struct.pack_into("<HH", out, 28 + 4*i, len(out)//4, n)
        out.extend(enc(blob))
    files[name] = extend_page(files[name], rows, pack=pack)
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


def fonts(root, pack=True):
    glyphs = donor(root)
    return {p.relative_to(root).as_posix(): complete(p.read_bytes(), glyphs, p.stem.startswith("telop"), pack=pack)
            for p in root.glob("*/psp/fnt/*.xf") if p.stem != "dbg"}
