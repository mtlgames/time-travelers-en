"""One file of a built disc, read back without unpacking the 600 MB install archive.

    python -X utf8 tools/debug/ondisc.py ISO psp/script/lua/menu/menu_tip.lua [OUT]     without OUT: size and SHA-1"""
import hashlib
import io
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))
import cri  # noqa: E402
import disc  # noqa: E402
import pgd  # noqa: E402
from unpack import unlayla  # noqa: E402


class Archive(io.RawIOBase):
    """TT1MEM.DNS as the plain CPK inside it, decrypted where it is read."""

    def __init__(self, f, offset):
        self.f, self.at = f, 0
        f.seek(offset)
        head = pgd.open_header(f.read(144))
        self.base, self.size = offset + head["data_offset"], head["data_size"]
        self.stream = pgd.Stream(head["dkey"], head["vkey"])

    def seek(self, pos, whence=0):
        self.at = pos + (0, self.at, self.size)[whence]
        return self.at

    def tell(self):
        return self.at

    def read(self, n=-1):
        n = self.size - self.at if n is None or n < 0 else min(n, self.size - self.at)
        first = self.at // 16 * 16
        self.f.seek(self.base + first)
        raw = self.f.read((self.at + n - first + 15) // 16 * 16)
        out = self.stream.xor(raw, first)[self.at - first:self.at - first + n]
        self.at += n
        return out


def read(iso, name):
    with open(iso, "rb") as f:
        place, = [e.offset for e in disc.listing(f) if e.name.endswith("TT1MEM.DNS")]
        archive = Archive(f, place)
        hits = [e for e in cri.read_tables(archive)[3] if cri.filename(e) == name]
        if not hits:
            raise KeyError(name)
        archive.seek(hits[0].off)
        data = archive.read(hits[0].csize)
        return unlayla(data) if hits[0].csize < hits[0].size else data


if __name__ == "__main__":
    found = read(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_bytes(found)
    print(len(found), hashlib.sha1(found).hexdigest())
