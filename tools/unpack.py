"""Unpack the disc's game data into work/extract/ (gitignored).

    python -X utf8 tools/unpack.py

iso/ = the disc files, tt1mem.cpk = the decrypted data-install archive, EBOOT.ELF = the decrypted executable,
mem/ = tt1mem.cpk's files, sep/<name>/ = the files of each nested per-story CPK, umd/ = TT1_PSP.CPK's fonts and menus.
CRILAYLA entries are written decompressed.
"""
import os
import struct
from pathlib import Path

import cri
import disc
import pgd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "work", "extract")
ISO = os.path.join(ROOT, "rom", "Time Travelers.iso")


def unlayla(c):
    """CRILAYLA: a bit stream read backwards from the end, then a 0x100-byte raw prefix."""
    usize, hsize = struct.unpack_from("<II", c, 8)
    out = bytearray(usize + 0x100)
    out[:0x100] = c[0x10 + hsize:0x10 + hsize + 0x100]
    src, bits, have = 0x10 + hsize - 1, 0, 0

    def take(n):
        nonlocal src, bits, have
        while have < n:
            bits = (bits << 8) | c[src]
            src -= 1
            have += 8
        have -= n
        v = bits >> have
        bits &= (1 << have) - 1
        return v

    dst = usize + 0xFF
    while dst >= 0x100:
        if not take(1):
            out[dst] = take(8)
            dst -= 1
            continue
        off = take(13) + 3
        n = 3
        for w in (2, 3, 5, 8):
            v = take(w)
            n += v
            if v != (1 << w) - 1:
                break
        else:
            while v == 255:
                v = take(8)
                n += v
        for _ in range(n):
            out[dst] = out[dst + off]
            dst -= 1
    return bytes(out)


def unpack_cpk(path, dest, skip=()):
    _, entries = cri.open_cpk(path)
    seen = {}
    with open(path, "rb") as f:
        for e in entries:
            name = cri.filename(e)
            if name.endswith(skip):
                continue
            extent = e.off, e.csize, e.size
            if name in seen:
                if seen[name] != extent:
                    raise ValueError(f"{name}: duplicate name with different data")
                continue
            seen[name] = extent
            f.seek(e.off)
            out = Path(dest) / name
            out.parent.mkdir(parents=True, exist_ok=True)
            with out.open("wb") as o:
                if f.read(8) == b"CRILAYLA":
                    f.seek(e.off)
                    o.write(unlayla(f.read(e.csize)))
                else:
                    f.seek(e.off)
                    disc.copy_bytes(f, o, e.csize)
                if o.tell() != e.size:
                    raise ValueError(f"{name}: unpacked {o.tell()} bytes, expected {e.size}")
    return len(entries)


def main(output=OUT):
    directory = Path(output) / "iso"
    if not directory.is_dir():
        disc.extract(ISO, directory)
    mem = os.path.join(output, "tt1mem.cpk")
    pgd.decrypt(directory / "PSP_GAME/INSDIR/TT1MEM.DNS", mem)
    import pyeboot.decrypt
    pyeboot.decrypt(str(directory / "PSP_GAME/SYSDIR/EBOOT.BIN"), os.path.join(output, "EBOOT.ELF"))
    print(unpack_cpk(mem, os.path.join(output, "mem")), "files in tt1mem.cpk")
    sep = os.path.join(output, "mem", "psp", "cpk", "separate")
    for name in sorted(os.listdir(sep)):
        print(name, unpack_cpk(os.path.join(sep, name), os.path.join(output, "sep", name[:-4])))
    unpack_cpk(directory / "PSP_GAME/USRDIR/TT1_PSP.CPK", os.path.join(output, "umd"),
               skip=(".pmf", ".awb"))


if __name__ == "__main__":
    main()
