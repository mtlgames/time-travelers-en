"""Unpack the disc's game data into work/extract/ (gitignored).

    python -X utf8 tools/unpack.py

iso/ = the disc files, tt1mem.cpk = the decrypted data-install archive, EBOOT.ELF = the decrypted executable,
mem/ = tt1mem.cpk's files, sep/<name>/ = the files of each nested per-story CPK, umd/ = TT1_PSP.CPK's fonts and menus.
CRILAYLA entries are written decompressed.
"""
import os
import struct
import subprocess
import sys

from skill import SKILL

sys.path.append(os.path.join(SKILL, "scripts"))
import cpk  # noqa: E402

import pgd  # noqa: E402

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
    _, entries = cpk.open_cpk(path)
    with open(path, "rb") as f:
        for e in entries:
            name = f"{e.dir}/{e.name}" if e.dir else e.name
            if name.endswith(skip):
                continue
            f.seek(e.off)
            data = f.read(e.csize)
            if data[:8] == b"CRILAYLA":
                data = unlayla(data)
            assert len(data) == e.size, (name, len(data), e.size)
            out = os.path.join(dest, name)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "wb") as o:
                o.write(data)
    return len(entries)


def main():
    disc = os.path.join(OUT, "iso")
    if not os.path.isdir(disc):
        subprocess.run([sys.executable, os.path.join(SKILL, "scripts", "iso9660.py"), "x", ISO, disc], check=True)
    mem = os.path.join(OUT, "tt1mem.cpk")
    pgd.decrypt(os.path.join(disc, "PSP_GAME", "INSDIR", "TT1MEM.DNS"), mem)
    import pyeboot.decrypt
    pyeboot.decrypt(os.path.join(disc, "PSP_GAME", "SYSDIR", "EBOOT.BIN"), os.path.join(OUT, "EBOOT.ELF"))
    print(unpack_cpk(mem, os.path.join(OUT, "mem")), "files in tt1mem.cpk")
    sep = os.path.join(OUT, "mem", "psp", "cpk", "separate")
    for name in sorted(os.listdir(sep)):
        print(name, unpack_cpk(os.path.join(sep, name), os.path.join(OUT, "sep", name[:-4])))
    unpack_cpk(os.path.join(disc, "PSP_GAME", "USRDIR", "TT1_PSP.CPK"), os.path.join(OUT, "umd"),
               skip=(".pmf", ".awb"))


if __name__ == "__main__":
    main()
