"""Phase 1 done-when: the recon notes exist and their main claims hold on the disc.

    python -X utf8 tools/recon_check.py

Checks the dump's hash, unpacks it, parses and decodes every cfg.bin text file, decodes every menu, telop, tip and TT
Phone texture, and reads every font's code table.
"""
import glob
import os
import struct
import subprocess
import sys

import cfgbin
import level5

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "tools")
EXTRACT = os.path.join(ROOT, "work", "extract")
TEXT_KEY = 0x58ECE6D7


def files(pattern):
    found = sorted(glob.glob(os.path.join(EXTRACT, pattern), recursive=True))
    assert found, f"nothing matches {pattern}"
    return found


def read(path):
    with open(path, "rb") as f:
        return f.read()


def strings(data):
    """Every text-entry string of one cfg.bin, decoded."""
    entries, so, _ = cfgbin.parse(data)
    return [cfgbin.string(data, so, v).decode("cp932")
            for key, values in entries if key == TEXT_KEY for kind, v in values if kind == 0 and v >= 0]


def main():
    for name in ("disc", "text", "font", "graphics"):
        assert os.path.getsize(os.path.join(ROOT, "docs", "re", name + ".md")) > 500, name
    for script in ("check_rom.py", "unpack.py"):
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(TOOLS, script)], check=True, cwd=ROOT)

    events = []
    for path in files("mem/psp/txt/event/pck/*.pck"):
        for _, member in cfgbin.pck_split(read(path)):
            _, count = struct.unpack_from("<HH", member, 0)
            events += strings(member[4 + 4 * count:])
    other = []
    for folder in ("help", "tip", "tutorial", "outline", "staffroll"):
        for path in files(f"mem/psp/txt/{folder}/*.bin"):
            other += strings(read(path))
    assert len(set(events)) > 8000 and len(set(other)) > 1400, (len(set(events)), len(set(other)))

    textures = set()
    for pattern in ("mem/psp/menu/*.x[aci]", "umd/psp/menu/**/*.x[ai]", "mem/psp/tip/*", "sep/*/psp/telop/*",
                    "sep/TTP/psp/ttp/menu/*", "sep/TTP/psp/ttp/call/sp_*/*.x[ac]"):
        for path in files(pattern):
            data = read(path)
            for _, texture in level5.textures(path, data):
                if texture not in textures:
                    level5.imgp(texture)
                    textures.add(texture)

    fonts = 0
    for path in files("*/psp/fnt/*.xf"):
        table = dict(level5.xpck(read(path)))["FNT.bin"]
        offset = struct.unpack_from("<H", table, 0x20)[0] * 4
        codes = [c for c, in struct.iter_unpack("<H6x", level5.decompress(table[offset:]))]
        assert codes == sorted(codes), path
        fonts += 1
    print(f"recon ok: {len(set(events))} event strings, {len(set(other))} other text strings, "
          f"{len(textures)} textures, {fonts} fonts")


if __name__ == "__main__":
    main()
