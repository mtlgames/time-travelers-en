"""Every story event on the disc, named: python -X utf8 tools/debug/events.py [EVENT]

The members of txt/event/pck/*.pck are keyed by CRC32 of the scene name, so names found anywhere on the disc (file
list, time travel chart, EBOOT) resolve them. Needs tools/unpack.py output. With EVENT it prints that event's strings
by index (the string id is EVENT:index)."""
import functools
import glob
import re
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import cfgbin  # noqa: E402

EXTRACT = ROOT / "work/extract"
TEXT_KEY = 0x58ECE6D7


def candidate_names(root=EXTRACT):
    blob = b"\n".join(p.name.encode() for p in (root / "mem").rglob("*"))
    blob += b"\n" + b"\n".join(p.read_bytes() for p in
                              [root / "EBOOT.ELF", root / "mem/psp/script/tt1.flo",
                               *sorted(root.glob("mem/psp/script/*.scn"))])
    names = set()
    for m in re.finditer(rb"[A-Z]\d\d[A-Z]_\d{4}[A-Za-z_0-9]*", blob):
        name = m.group().decode()
        base = name[:9]
        names |= {name, base}
        for stem in [base, *(base + c for c in "abcdefghij")]:
            names |= {stem, *(f"{stem}_{i}" for i in range(1, 6))}
    return names


def members(pck):
    """(hash, cfg.bin bytes) of one event pck."""
    for key, member in cfgbin.pck_split(Path(pck).read_bytes()):
        count = int.from_bytes(member[2:4], "little")
        yield key, member[4 + 4 * count:]


@functools.cache
def events():
    """{event name: its cfg.bin}. A member whose name isn't on the disc is listed as <chapter>_?<hash>."""
    by_hash = {zlib.crc32(n.encode()): n for n in candidate_names()}
    out = {}
    for pck in sorted(glob.glob(str(EXTRACT / "mem/psp/txt/event/pck/*.pck"))):
        for key, data in members(pck):
            out[by_hash.get(key, f"{Path(pck).stem}_?{key:08x}")] = data
    return out


def strings(data):
    """The raw cp932 text strings of one event, in entry order."""
    entries, so, _ = cfgbin.parse(data)
    return [cfgbin.string(data, so, v) for key, values in entries if key == TEXT_KEY
            for kind, v in values if kind == 0 and v >= 0]


if __name__ == "__main__":
    if sys.argv[1:]:
        for i, s in enumerate(strings(events()[sys.argv[1]])):
            print(f"{sys.argv[1]}:{i}\t{s.decode('cp932')}")
    else:
        for name, data in events().items():
            print(name, len(strings(data)), sep="\t")
