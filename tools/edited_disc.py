"""Write changed Level-5 files without moving unrelated CPK records."""
from collections import defaultdict
import io
import shutil
import struct
from pathlib import Path

import cri
import disc
import pgd
from unpack import unlayla

DNS = "PSP_GAME/INSDIR/TT1MEM.DNS"
UMD = "PSP_GAME/USRDIR/TT1_PSP.CPK"
BOOT = "PSP_GAME/SYSDIR/EBOOT.BIN"


def compress(data):
    """Encode the backwards CRILAYLA stream used by CRI, with a raw 256-byte prefix."""
    if len(data) < 280:
        return data
    src = data[256:][::-1]
    n = len(src)
    encoded = bytearray()
    bits = count = 0

    def emit(nb, value):
        nonlocal bits, count
        bits = bits << nb | value
        count += nb
        while count >= 8:
            count -= 8
            encoded.append(bits >> count)
            bits &= (1 << count) - 1

    head, prev_pos = {}, [-1] * n

    def insert(p):
        if p + 3 <= n:
            key = src[p:p + 3]
            prev_pos[p] = head.get(key, -1)
            head[key] = p

    def match(pos):
        best_len, best_off = 2, 0
        if pos + 3 <= n:
            p = head.get(src[pos:pos + 3], -1)
            limit = max(0, pos - 8194)
            steps = 0
            while p >= limit and steps < 512:
                if pos - p >= 3 and pos + best_len < n and src[p + best_len] == src[pos + best_len]:
                    length = 3
                    while pos + length < n and src[p + length] == src[pos + length]:
                        length += 1
                    if length > best_len:
                        best_len, best_off = length, pos - p - 3
                        if length >= 256:
                            break
                p = prev_pos[p]
                steps += 1
        return best_len, best_off

    pos = 0
    while pos < n:
        length, off = match(pos)
        if length >= 3:
            insert(pos)
            next_len, _ = match(pos + 1) if length < 64 and pos + 1 < n else (0, 0)
            if next_len > length + 1:
                emit(9, src[pos])
                pos += 1
                continue
            emit(14, 8192 + off)
            left, width = length - 3, 2
            while True:
                cap = (1 << width) - 1
                emit(width, min(left, cap))
                if left < cap:
                    break
                left -= cap
                width = {2: 3, 3: 5, 5: 8, 8: 8}[width]
            for i in range(pos + 1, pos + length):
                insert(i)
            pos += length
        else:
            emit(9, src[pos])
            insert(pos)
            pos += 1
    emit(8 - count, 0)
    encoded.extend(bytes(-len(encoded) % 4))
    block = b"CRILAYLA" + struct.pack("<II", n, len(encoded)) + encoded[::-1] + data[:256]
    if len(block) >= len(data):
        return data
    if unlayla(block) != data:
        raise ValueError("CRILAYLA roundtrip failed")
    return block


def archive(path, files, nested=False):
    """Keep unchanged offsets. Reuse an edited file's own slot; for nested CPKs, pack overflowing edits into
    contiguous edited runs or freed holes so the nested CPK keeps its size inside PGD-encrypted TT1MEM.DNS."""
    buf = bytearray(path.read_bytes())
    info, table, toc, entries = cri.read_tables(io.BytesIO(buf))
    head = cri.Utf(buf, 16)
    rows = defaultdict(list)
    for i, e in enumerate(entries):
        rows[e.off].append((i, e))
    remaining = set(files)
    etoc = info.get("EtocOffset")
    trailer = buf[etoc:] if etoc else b""
    if etoc:
        del buf[etoc:]
    align = info["Align"]
    unpacked_delta = stored_delta = 0

    def slot_end(off, csize):
        return min(len(buf), off + csize + (-csize % align))

    def place(group, off, raw, payload):
        nonlocal unpacked_delta, stored_delta
        buf[off:off + len(payload)] = payload
        for idx, entry in group:
            unpacked_delta += len(raw) - entry.size
            stored_delta += len(payload) - entry.csize
            toc.set(table, idx, "FileOffset", off - info["TocOffset"])
            toc.set(table, idx, "FileSize", len(payload))
            toc.set(table, idx, "ExtractSize", len(raw))

    ordered = sorted(rows.items())
    edited = []
    for off, group in ordered:
        names = {cri.filename(e) for _, e in group}
        if names.isdisjoint(files):
            continue
        name = next(iter(names))
        if not names <= files.keys() or any(files[k] != files[name] for k in names):
            raise ValueError(f"conflicting shared extent: {names}")
        remaining -= names
        raw = files[name]
        first = group[0][1]
        end = slot_end(off, first.csize)
        payload = compress(raw) if nested and len(raw) > end - off else raw
        edited.append([off, end, group, raw, payload])
    if remaining:
        raise KeyError(sorted(remaining)[:5])

    overflow, holes, done = [], [], set()
    # Group contiguous edited slots: if one overflows while an adjacent edited slot shrank, pack the run together.
    i = 0
    while i < len(edited):
        j = i + 1
        while nested and j < len(edited) and edited[j][0] == edited[j - 1][1]:
            j += 1
        run = edited[i:j]
        i = j
        if len(run) > 1 and any(len(p) > end - off for off, end, _, _, p in run):
            packed = []
            for off, end, group, raw, payload in run:
                if len(payload) == len(raw) and len(raw) >= 280:
                    payload = compress(raw)
                packed.append((off, end, group, raw, payload))
            need = sum(len(p) + (-len(p) % align) for *_, p in packed)
            span = run[-1][1] - run[0][0]
            if need <= span:
                cursor = run[0][0]
                for off, end, group, raw, payload in packed:
                    place(group, cursor, raw, payload)
                    cursor += len(payload) + (-len(payload) % align)
                    done.add(off)
                if cursor < run[-1][1]:
                    holes.append([cursor, run[-1][1]])
                continue
        for off, end, group, raw, payload in run:
            if len(payload) <= end - off:
                place(group, off, raw, payload)
                done.add(off)
                tail = off + len(payload) + (-len(payload) % align)
                if nested and tail < end:
                    holes.append([tail, end])
            elif nested:
                overflow.append((group, raw, payload))
                holes.append([off, end])
                done.add(off)
            else:
                buf.extend(bytes(-len(buf) % align))
                place(group, len(buf), raw, payload)

    if overflow:
        # Place overflowing nested-CPK edits into freed holes; compress large uncompressed non-XPCK entries if needed.
        candidates = sorted(
            [(off, group) for off, group in ordered
             if off not in done and group[0][1].csize == group[0][1].size
             and not cri.filename(group[0][1]).endswith((".xc", ".xa", ".xi"))],
            key=lambda x: -x[1][0][1].size)
        cand_iter = iter(candidates)
        for group, raw, payload in sorted(overflow, key=lambda x: -len(x[2])):
            need = len(payload) + (-len(payload) % align)
            while True:
                fit = min((h for h in holes if h[1] - h[0] >= need), key=lambda h: h[1] - h[0], default=None)
                if fit is not None:
                    place(group, fit[0], raw, payload)
                    fit[0] += need
                    break
                nxt = next(cand_iter, None)
                if nxt is None:
                    buf.extend(bytes(-len(buf) % align))
                    place(group, len(buf), raw, payload)
                    break
                coff, cgroup = nxt
                ce = cgroup[0][1]
                cend = slot_end(coff, ce.csize)
                craw = bytes(buf[coff:coff + ce.size])
                cpayload = compress(craw)
                cused = len(cpayload) + (-len(cpayload) % align)
                if cused < cend - coff:
                    place(cgroup, coff, craw, cpayload)
                    holes.append([coff + cused, cend])

    head.set(buf, 0, "ContentSize", len(buf) + (-len(buf) % align) - info["ContentOffset"])
    # These counters in the original are twice the raw sum and raw + packed respectively.
    head.set(buf, 0, "EnabledPackedSize", info["EnabledPackedSize"] + 2 * unpacked_delta)
    head.set(buf, 0, "EnabledDataSize", info["EnabledDataSize"] + unpacked_delta + stored_delta)
    if etoc:
        buf.extend(bytes(-len(buf) % align))
        head.set(buf, 0, "EtocOffset", len(buf))
        buf.extend(trailer)
    buf[info["TocOffset"]:info["TocOffset"] + len(table)] = table
    for e in cri.read_tables(io.BytesIO(buf))[3]:
        name = cri.filename(e)
        if name in files:
            stored = buf[e.off:e.off + e.csize]
            if (unlayla(stored) if e.csize < e.size else stored) != files[name]:
                raise ValueError(f"{path}:{name}: verification failed")
    return buf


def package(original, content, output):
    """Serialize a data-install archive using the project's type-1 PGD codec."""
    with original.open("rb") as f:
        header = bytearray(f.read(144))
    fmt = pgd.open_header(bytes(header))
    if (fmt["data_offset"], fmt["key_index"], fmt["mac_type"]) != (144, 1, 1):
        raise ValueError("unexpected data-install format")
    version = fmt["vkey"]
    block = fmt["block_size"]
    descriptor = pgd.Stream(bytes(header[16:32]), version)
    fields = bytearray(descriptor.xor(bytes(header[48:96])))
    struct.pack_into("<I", fields, 20, len(content))
    header[48:96] = descriptor.xor(bytes(fields))
    stream = pgd.Stream(fmt["dkey"], version)
    table = bytearray()
    with output.open("wb") as dst:
        dst.write(header)
        step = block * 4096
        for pos in range(0, len(content), step):
            chunk = bytes(content[pos:pos + step])
            encoded = stream.xor(chunk + bytes(-len(chunk) % 16), pos)
            dst.write(encoded)
            end = len(encoded) // block * block
            table.extend(pgd.macs(encoded[:end], block, version))
            if end < len(encoded):
                table.extend(pgd.mac(encoded[end:], version))
        dst.write(table)
        pgd.seal(header, bytes(table), version)
        dst.seek(0)
        dst.write(header)
    if pgd.open_header(bytes(header)) != dict(fmt, data_size=len(content)):
        raise ValueError("data-install header roundtrip failed")


def executable(elf, work):
    import pyeboot
    source = work / "edited.elf"
    signed = work / "EBOOT.BIN"
    verify = work / "verify.elf"
    source.write_bytes(elf)
    pyeboot.sign(str(source), str(signed), "1")
    pyeboot.decrypt(str(signed), str(verify))
    if verify.read_bytes()[:len(elf)] != elf:
        raise ValueError("EBOOT roundtrip failed")
    return signed


def image(iso, output, replacements):
    """Write the last file in place, then append other files that need more sectors."""
    shutil.copyfile(iso, output)
    with output.open("r+b") as dst:
        entries = disc.listing(dst)
        for e in reversed(entries):
            if e.name not in replacements:
                continue
            path = replacements[e.name]
            size = path.stat().st_size
            off = e.offset
            if e != entries[-1] and size > e.size:
                dst.seek(0, 2)
                off = dst.tell() + (-dst.tell() % disc.SECTOR)
            dst.seek(off)
            with path.open("rb") as src:
                shutil.copyfileobj(src, dst)
            dst.seek(e.record + 2)
            dst.write(disc._both(off // disc.SECTOR) + disc._both(size))
        dst.seek(0, 2)
        dst.write(bytes(-dst.tell() % disc.SECTOR))
        sectors = dst.tell() // disc.SECTOR
        dst.seek(disc.PVD + 80)
        dst.write(disc._both(sectors))


def build(root, work, edits, output):
    by_archive = defaultdict(dict)
    replacements = {}
    for path, data in edits.items():
        if path == "EBOOT.ELF":
            replacements[BOOT] = executable(data, work)
            continue
        group, member = path.split("/psp/")
        by_archive[group]["psp/" + member] = data
    if "umd" in by_archive:
        replacements[UMD] = work / "TT1_PSP.CPK"
        replacements[UMD].write_bytes(archive(root / "iso" / UMD, by_archive.pop("umd")))
    mem = by_archive.pop("mem", {})
    for group, files in by_archive.items():
        assert group.startswith("sep/")
        name = "psp/cpk/separate/" + Path(group).name + ".cpk"
        mem[name] = archive(root / "mem" / name, files, nested=True)
    print("Writing data-install archive", flush=True)
    replacements[DNS] = work / "TT1MEM.DNS"
    package(root / "iso" / DNS, archive(root / "tt1mem.cpk", mem), replacements[DNS])
    output.parent.mkdir(exist_ok=True)
    image(Path("rom/Time Travelers.iso"), output, replacements)
