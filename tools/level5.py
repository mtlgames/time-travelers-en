"""Level-5 (PSP) containers and textures: compression, XPCK archives (.xa .xc .xf .xk .xv .xr), IMGP textures (.xi).

    python -X utf8 tools/level5.py list FILE.xa
    python -X utf8 tools/level5.py png OUTDIR FILE_OR_DIR...   every unique texture as OUTDIR/<sha1>.png + index.tsv
"""
import hashlib
import heapq
import os
import struct
import sys
from collections import Counter


def decompress(data):
    """A block with a u32 header: size << 3 | method (0 raw, 1 LZ10, 2 Huffman4, 3 Huffman8, 4 RLE)."""
    (head,) = struct.unpack_from("<I", data, 0)
    method, size = head & 7, head >> 3
    src, out = 4, bytearray()
    if method == 0:
        return bytes(data[4:4 + size])
    if method == 1:
        while len(out) < size:
            flags = data[src]
            src += 1
            for bit in range(8):
                if len(out) >= size:
                    break
                if flags & (0x80 >> bit):
                    a, b = data[src], data[src + 1]
                    src += 2
                    disp = ((a & 0xF) << 8 | b) + 1
                    for _ in range((a >> 4) + 3):
                        out.append(out[-disp])
                else:
                    out.append(data[src])
                    src += 1
    elif method in (2, 3):
        width = 4 if method == 2 else 8
        tree = data[src:src + (data[src] + 1) * 2]
        src += len(tree)
        symbols, node, pos = [], tree[1], 1
        need = size * 8 // width
        while len(symbols) < need:
            (word,) = struct.unpack_from("<I", data, src)
            src += 4
            for bit in range(31, -1, -1):
                right = (word >> bit) & 1
                child = (pos & ~1) + (node & 0x3F) * 2 + 2 + right
                if node & (0x40 if right else 0x80):
                    symbols.append(tree[child])
                    node, pos = tree[1], 1
                    if len(symbols) == need:
                        break
                else:
                    node, pos = tree[child], child
        out = bytearray(symbols) if width == 8 else bytearray(
            symbols[i] | symbols[i + 1] << 4 for i in range(0, need, 2))
    elif method == 4:
        while len(out) < size:
            flag = data[src]
            src += 1
            if flag & 0x80:
                out += data[src:src + 1] * ((flag & 0x7F) + 3)
                src += 1
            else:
                out += data[src:src + flag + 1]
                src += flag + 1
    else:
        raise ValueError(f"compression method {method}")
    return bytes(out[:size])


def xpck(data):
    """[(name, bytes)] of an XPCK archive."""
    if data[:4] != b"XPCK":
        raise ValueError("not XPCK")
    count, info_off, name_off, data_off, info_size, name_size = struct.unpack_from("<6H", data, 4)
    count &= 0xFFF
    info_off, name_off, data_off, name_size = info_off * 4, name_off * 4, data_off * 4, name_size * 4
    names = decompress(data[name_off:name_off + name_size])
    files = []
    for i in range(count):
        _, name, off, size, off_hi, size_hi = struct.unpack_from("<IHHHBB", data, info_off + 12 * i)
        start = data_off + (off | off_hi << 16) * 4
        label = names[name:names.index(0, name)].decode("cp932")
        files.append((label, data[start:start + (size | size_hi << 16)]))
    return files


def _huff8(data):
    """Level-5 Huffman-8 block (method 3), or None if the tree doesn't fit or isn't smaller than raw."""
    freq = Counter(data)
    if len(freq) < 2:
        return None
    heap = [(c, i, sym) for i, (sym, c) in enumerate(freq.items())]
    heapq.heapify(heap)
    nid = len(heap)
    while len(heap) > 1:
        c1, _, n1 = heapq.heappop(heap)
        c2, _, n2 = heapq.heappop(heap)
        heapq.heappush(heap, (c1 + c2, nid, (n1, n2)))
        nid += 1
    root = heap[0][2]

    def internals(n):
        return 0 if isinstance(n, int) else 1 + internals(n[0]) + internals(n[1])

    tree, q = bytearray([0, 0]), [(1, root)]
    while q:
        nxt = len(tree)
        q.sort(key=lambda x: x[0])
        idx = 0 if (nxt - (q[0][0] & ~1) - 2) // 2 >= 62 else min(range(len(q)), key=lambda i: internals(q[i][1]))
        pos, (left, right) = q.pop(idx)
        off = (nxt - (pos & ~1) - 2) // 2
        if off > 63:
            return None
        tree[pos] = (0x80 if isinstance(left, int) else 0) | (0x40 if isinstance(right, int) else 0) | off
        tree.extend([left if isinstance(left, int) else 0, right if isinstance(right, int) else 0])
        if not isinstance(left, int):
            q.append((nxt, left))
        if not isinstance(right, int):
            q.append((nxt + 1, right))
    tree.extend(bytes(-len(tree) % 4))
    if len(tree) > 512:
        return None
    tree[0] = len(tree) // 2 - 1
    codes = {}

    def walk(node, bits, nbits):
        if isinstance(node, int):
            codes[node] = (bits, nbits)
        else:
            walk(node[0], bits << 1, nbits + 1)
            walk(node[1], (bits << 1) | 1, nbits + 1)

    walk(root, 0, 0)
    words, acc, bits = [], 0, 0
    for b in data:
        c, n = codes[b]
        acc = (acc << n) | c
        bits += n
        while bits >= 32:
            bits -= 32
            words.append((acc >> bits) & 0xFFFFFFFF)
            acc &= (1 << bits) - 1
    if bits:
        words.append((acc << (32 - bits)) & 0xFFFFFFFF)
    block = struct.pack("<I", len(data) << 3 | 3) + bytes(tree) + struct.pack(f"<{len(words)}I", *words)
    return block if len(block) < len(data) + 4 else None


def compress(data):
    """The shortest of raw, LZ10 and (when LZ10 doesn't shrink) Huffman-8, with the u32 header."""
    out, pos, size = bytearray(), 0, len(data)
    while pos < size:
        at = len(out)
        out.append(0)
        for bit in range(8):
            if pos >= size:
                break
            best = 0
            if data[pos:pos + 18] == data[pos - 1:pos] * 18:  # a run: the search below would be slow
                best, where = 18, pos - 1
            elif data.rfind(data[pos:pos + 3], max(0, pos - 4096), pos + 2) >= 0 and pos + 3 <= size:
                low, high = 3, min(18, size - pos)
                while low <= high:
                    mid = (low + high) // 2
                    found = data.rfind(data[pos:pos + mid], max(0, pos - 4096), pos + mid - 1)
                    if found >= 0:
                        best, where, low = mid, found, mid + 1
                    else:
                        high = mid - 1
            if best:
                out[at] |= 0x80 >> bit
                disp = pos - where - 1
                out += bytes(((best - 3) << 4 | disp >> 8, disp & 255))
                pos += best
            else:
                out.append(data[pos])
                pos += 1
    if len(out) < size:
        block = struct.pack("<I", size << 3 | 1) + bytes(out)
    else:
        block = _huff8(data) or struct.pack("<I", size << 3) + bytes(data)
    if decompress(block) != data:
        raise ValueError("compression round trip failed")
    return block


def repack(data, new):
    """The XPCK archive with the members in {name: bytes} replaced. Every file is followed by 1 to 4 zero bytes."""
    count, info_off, _, data_off = struct.unpack_from("<4H", data, 4)
    count &= 0xFFF
    members = xpck(data)
    missing = new.keys() - {name for name, _ in members}
    if missing:
        raise KeyError(sorted(missing))
    rows = [struct.unpack_from("<IHHHBB", data, info_off * 4 + 12 * i) for i in range(count)]
    out, body = bytearray(data[:data_off * 4]), bytearray()
    for i in sorted(range(count), key=lambda i: rows[i][2] | rows[i][4] << 16):
        name, old = members[i]
        sub = new.get(name, old)
        off, size = len(body) // 4, len(sub)
        struct.pack_into("<IHHHBB", out, info_off * 4 + 12 * i, rows[i][0], rows[i][1],
                         off & 0xFFFF, size & 0xFFFF, off >> 16, size >> 16)
        body += sub + bytes(4 - size % 4)
    struct.pack_into("<I", out, 0x10, len(body) // 4)
    return bytes(out + body)


def _index(pbi):
    """Vertex numbers of an XPVI index buffer: two triangles, so six numbers, per quad."""
    at, count = struct.unpack_from("<HI", pbi, 6)
    return struct.unpack(f"<{count}H", decompress(pbi[at:])[:2 * count])


def sprites(data):
    """[(name, [(u0, v0, u1, v1, x0, y0, x1, y1), ...])]: the texture cell and screen place of every quad, in pixels.

    One row per index buffer, numbered as in the archive. Screen origin is the middle of the 480x272 screen."""
    files = dict(xpck(data))
    if "000.pvb" not in files:
        return []
    sub = files["000.pvb"]
    _, body, stride, count = struct.unpack_from("<4H", sub, 6)
    raw = decompress(sub[body:])
    points = [struct.unpack_from("<4f", raw, i * stride) for i in range(count)]
    rows = []
    for name in sorted(n for n in files if n.endswith(".pbi")):
        index = _index(files[name])
        quads = []
        for i in range(0, len(index) - 5, 6):
            corner = [points[k] for k in index[i:i + 6]]
            u, v, x, y = zip(*corner)
            quads.append((min(u), min(v), max(u), max(v), min(x), min(y), max(x), max(y)))
        rows.append((name, quads))
    return rows


def move(data, changes):
    """The archive with quads changed: {(pbi name, quad number): (u0, v0, u1, v1, x0, y0, x1, y1)}, None keeps a value."""
    files = dict(xpck(data))
    sub = files["000.pvb"]
    _, body, stride, count = struct.unpack_from("<4H", sub, 6)
    raw = bytearray(decompress(sub[body:]))
    old = {name: quads for name, quads in sprites(data)}
    for (name, quad), new in changes.items():
        was = old[name][quad]
        for k in set(_index(files[name])[6 * quad:6 * quad + 6]):
            point = list(struct.unpack_from("<4f", raw, k * stride))
            for axis in range(4):
                low, high = was[axis % 2 + axis // 2 * 4], was[axis % 2 + axis // 2 * 4 + 2]
                side = axis % 2 + axis // 2 * 4 + (2 if abs(point[axis] - high) < abs(point[axis] - low) else 0)
                if new[side] is not None:
                    point[axis] = new[side]
            struct.pack_into("<4f", raw, k * stride, *point)
    return repack(data, {"000.pvb": sub[:body] + compress(bytes(raw))})


def quantize(image, original):
    """(256 palette entries, one index per pixel). Pixels equal to the original's keep their exact colour."""
    import numpy as np

    new = np.asarray(image.convert("RGBA")).reshape(-1, 4)
    old = np.asarray(original.convert("RGBA")).reshape(-1, 4)
    codes = new.astype(np.uint32) @ np.array([1, 1 << 8, 1 << 16, 1 << 24], np.uint32)
    was = old.astype(np.uint32) @ np.array([1, 1 << 8, 1 << 16, 1 << 24], np.uint32)
    kept = np.unique(codes[codes == was])
    fresh, counts = np.unique(codes[codes != was], return_counts=True)
    counts = counts[~np.isin(fresh, kept)]
    fresh = fresh[~np.isin(fresh, kept)]

    def split(values):
        return np.stack([values >> s & 255 for s in (0, 8, 16, 24)], 1).astype(np.float64)

    room = 256 - len(kept)
    if room < 0:
        raise ValueError(f"{len(kept)} unchanged colours")
    if len(fresh) <= room:
        palette = np.concatenate([kept, fresh]).astype(np.uint32)
    elif room == 0:
        palette = kept
    else:  # k-means on premultiplied colour, seeded with the most used colours
        def space(values):
            c = split(values)
            return np.concatenate([c[:, :3] * c[:, 3:] / 255, c[:, 3:]], 1)
        points, weight = space(fresh), counts.astype(float)
        fixed = space(kept) if len(kept) else np.zeros((0, 4))
        centre = points[np.argsort(-weight, kind="stable")[:1]]
        while len(centre) < room:  # farthest point, weighted: covers thin antialiased ramps too
            every = np.concatenate([fixed, centre])
            gap = ((points[:, None] - every[None]) ** 2).sum(2).min(1) if len(points) * len(every) < 4e6 else None
            if gap is None:
                gap = np.min([((points - e) ** 2).sum(1) for e in every], 0)
            worst = np.argsort(-gap * np.sqrt(weight), kind="stable")[:max(1, (room - len(centre)) // 4)]
            centre = np.concatenate([centre, points[worst]])
        for _ in range(6):
            every = np.concatenate([fixed, centre])
            near = np.argmin([((points - e) ** 2).sum(1) for e in every], 0) - len(fixed)
            for k in range(room):
                mine = near == k
                if mine.any():
                    centre[k] = np.average(points[mine], 0, weight[mine])
        alpha = centre[:, 3:].round().clip(0, 255)
        rgb = (centre[:, :3] * 255 / np.maximum(centre[:, 3:], 1)).round().clip(0, 255)
        whole = np.concatenate([rgb, alpha], 1).astype(np.uint32)
        palette = np.concatenate([kept, whole @ np.array([1, 1 << 8, 1 << 16, 1 << 24], np.uint32)]).astype(np.uint32)
    colours, back = np.unique(codes, return_inverse=True)
    exact = {int(c): i for i, c in reversed(list(enumerate(palette)))}
    table = split(palette)
    table = np.concatenate([table[:, :3] * table[:, 3:] / 255, table[:, 3:]], 1)
    lookup = np.zeros(len(colours), np.uint8)
    for i, c in enumerate(colours):
        if int(c) in exact:
            lookup[i] = exact[int(c)]
        else:
            p = split(np.array([c], np.uint32))[0]
            p[:3] *= p[3] / 255
            lookup[i] = ((table - p) ** 2).sum(1).argmin()
    palette = np.concatenate([palette, np.zeros(256 - len(palette), np.uint32)]).astype("<u4")
    return palette.tobytes(), lookup[back.reshape(-1)].tobytes()


def encode(data, image):
    """The IMGP texture with a new picture of the same size (8-bit indexed, or 32-bit pixels without a palette)."""
    width, height, pal_info, pal_count, img_info, _ = struct.unpack_from("<6H", data, 0x10)
    (data_off,) = struct.unpack_from("<I", data, 0x1C)
    if image.size != (width, height):
        raise ValueError(f"size {image.size}, not {(width, height)}")
    if data[0x0D] == 32 and not pal_count:
        palette, pixels, step = None, image.convert("RGBA").tobytes(), 4
    elif data[0x0D] == 8 and pal_count and struct.unpack_from("<H", data, pal_info + 8)[0] == 256:
        (palette, pixels), step = quantize(image, imgp(data)), 1
        pal_at, pal_size = struct.unpack_from("<II", data, pal_info)
        old = decompress(data[data_off + pal_at:data_off + pal_at + pal_size])
        if len(old) == 512:  # 16-bit 5551 palette
            words = [(palette[i] >> 3) | (palette[i + 1] >> 3) << 5 | (palette[i + 2] >> 3) << 10
                     | (palette[i + 3] >> 7) << 15 for i in range(0, 1024, 4)]
            palette = struct.pack("<256H", *words)
    else:
        raise ValueError("only 8-bit textures with 256 colours and 32-bit textures")
    width *= step  # in bytes
    stride = -(-width // 16) * 16
    rows = -(-height // 8) * 8
    linear = bytearray(stride * rows)
    for y in range(height):
        linear[y * stride:y * stride + width] = pixels[y * width:(y + 1) * width]
    swizzled = bytearray()
    for by in range(0, rows, 8):
        for bx in range(0, stride, 16):
            for y in range(by, by + 8):
                swizzled += linear[y * stride + bx:y * stride + bx + 16]
    seen, table, tiles = {}, [], bytearray()
    for i in range(0, len(swizzled), 64 * step):
        tile = bytes(swizzled[i:i + 64 * step])
        if tile not in seen:
            seen[tile] = len(seen)
            tiles += tile
        table.append(seen[tile])
    out = bytearray(data[:data_off])
    places = []
    for part in (palette, struct.pack(f"<{len(table)}h", *table), bytes(tiles)):
        if part is not None:
            block = compress(part)
            places.append((len(out) - data_off, len(block)))
            out += block + bytes(-len(block) % 4)
    if palette is not None:
        struct.pack_into("<II", out, pal_info, *places[0])
    struct.pack_into("<4I", out, img_info, *places[-2], *places[-1])
    return bytes(out)


def _colour(palette, i, fmt_bytes):
    if fmt_bytes == 2:
        (v,) = struct.unpack_from("<H", palette, 2 * i)
        r, g, b = ((v >> s & 31) * 255 // 31 for s in (0, 5, 10))
        return r, g, b, 255 if v >> 15 else 0
    return tuple(palette[4 * i:4 * i + 4])


def imgp(data):
    """An IMGP texture as a PIL RGBA image."""
    from PIL import Image

    if data[:4] != b"IMGP":
        raise ValueError("not IMGP")
    bpp = data[0x0D]
    width, height, pal_info, pal_count, img_info, _ = struct.unpack_from("<6H", data, 0x10)
    (data_off,) = struct.unpack_from("<I", data, 0x1C)
    palette, fmt_bytes = b"", 4
    if pal_count:  # no palette: 32-bit pixels
        pal_off, pal_size, colours = struct.unpack_from("<IIH", data, pal_info)
        palette = decompress(data[data_off + pal_off:data_off + pal_off + pal_size])
        fmt_bytes = len(palette) // colours
    table_off, table_size, tiles_off, tiles_size = struct.unpack_from("<4I", data, img_info)
    table = decompress(data[data_off + table_off:data_off + table_off + table_size])
    tiles = decompress(data[data_off + tiles_off:data_off + tiles_off + tiles_size])
    lut = [bytes(_colour(palette, i, fmt_bytes)) for i in range(len(palette) // fmt_bytes)]
    lut += [bytes(4)] * (256 - len(lut))
    tile_bytes = 64 * bpp // 8
    indices = struct.unpack(f"<{len(table) // 2}h", table[:len(table) // 2 * 2])
    # the table rebuilds a PSP-swizzled buffer: tiles in order, then blocks of 16 bytes x 8 rows
    empty = bytes(tile_bytes)
    buffer = b"".join(empty if t < 0 else tiles[t * tile_bytes:(t + 1) * tile_bytes] for t in indices)
    stride = -(-width * bpp // 8 // 16) * 16
    linear = bytearray(stride * height)
    across = stride // 16
    for block in range(len(buffer) // 128):
        by, bx = divmod(block, across)
        for row in range(8):
            y = by * 8 + row
            if y < height:
                start = y * stride + bx * 16
                linear[start:start + 16] = buffer[block * 128 + row * 16:block * 128 + row * 16 + 16]
    if bpp == 32:
        rgba = bytes(linear)
    else:
        pixels = bytes(v for b in linear for v in (b & 15, b >> 4)) if bpp == 4 else linear
        rgba = b"".join(map(lut.__getitem__, pixels))
    full = Image.frombytes("RGBA", (stride * 8 // bpp, height), rgba)
    return full.crop((0, 0, width, height))


def textures(path, data):
    """(label, IMGP bytes) for every texture in a file, XPCK archives opened recursively."""
    if data[:4] == b"IMGP":
        yield path, data
    elif data[:4] == b"XPCK":
        for name, sub in xpck(data):
            yield from textures(f"{path}:{name}", sub)


def export(outdir, roots):
    os.makedirs(outdir, exist_ok=True)
    seen, rows, failed = {}, [], []
    for root in roots:
        paths = [root] if os.path.isfile(root) else sorted(
            os.path.join(d, f) for d, _, files in os.walk(root) for f in files)
        for path in paths:
            path = path.replace("\\", "/")
            with open(path, "rb") as f:
                head = f.read(4)
                if head not in (b"XPCK", b"IMGP"):
                    continue
                data = head + f.read()
            try:
                for label, tex in textures(path, data):
                    key = hashlib.sha1(tex).hexdigest()[:12]
                    if key not in seen:
                        image = imgp(tex)
                        image.save(os.path.join(outdir, key + ".png"))
                        seen[key] = image.size
                    w, h = seen[key]
                    rows.append(f"{key}\t{w}\t{h}\t{label}\n")
            except Exception as error:  # report every failure at the end, keep going
                failed.append(f"{path}: {type(error).__name__} {error}")
    with open(os.path.join(outdir, "index.tsv"), "w", encoding="utf-8") as f:
        f.writelines(rows)
    print(f"{len(seen)} unique textures, {len(rows)} copies, {len(failed)} failed")
    for line in failed[:20]:
        print(" ", line)
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "list":
        with open(sys.argv[2], "rb") as fh:
            for name, sub in xpck(fh.read()):
                print(f"{len(sub):9d} {name} {sub[:4]!r}")
    elif len(sys.argv) >= 4 and sys.argv[1] == "png":
        sys.exit(export(sys.argv[2], sys.argv[3:]))
    else:
        sys.exit(__doc__)
