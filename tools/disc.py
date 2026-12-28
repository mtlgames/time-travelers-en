"""Stream the UMD's ISO9660 files, retaining non-file sectors and directory metadata."""
import shutil
import struct
from typing import NamedTuple

SECTOR = 2048
PVD = 16 * SECTOR


class File(NamedTuple):
    name: str
    offset: int
    size: int
    record: int


def _directory(f, root, prefix):
    sector, size = struct.unpack_from("<I4xI", root, 2)
    start = sector * SECTOR
    f.seek(start)
    data = f.read(size)
    i = 0
    while i < size:
        length = data[i]
        if not length:
            i += SECTOR - i % SECTOR
            continue
        record = data[i:i + length]
        name = record[33:33 + record[32]]
        if name not in (b"\0", b"\1"):
            path = prefix + name.decode("ascii").split(";")[0]
            if record[25] & 2:
                yield from _directory(f, record, path + "/")
            else:
                lba, n = struct.unpack_from("<I4xI", record, 2)
                yield File(path, lba * SECTOR, n, start + i)
        i += length


def listing(f):
    f.seek(PVD)
    pvd = f.read(SECTOR)
    if pvd[:6] != b"\x01CD001":
        raise ValueError("missing ISO9660 primary volume descriptor")
    files = sorted(_directory(f, pvd[156:190], ""), key=lambda item: item.offset)
    if not files:
        raise ValueError("empty disc")
    return files


def copy_bytes(src, dst, n):
    while n > 0:
        data = src.read(min(n, 1024 * 1024))
        if not data:
            raise EOFError(f"short read, {n} bytes missing")
        dst.write(data)
        n -= len(data)


def extract(iso, directory):
    with open(iso, "rb") as src:
        files = listing(src)
        for item in files:
            path = directory / item.name
            path.parent.mkdir(parents=True, exist_ok=True)
            src.seek(item.offset)
            with path.open("wb") as dst:
                copy_bytes(src, dst, item.size)
    return files


def _both(n):
    return struct.pack("<I", n) + struct.pack(">I", n)


def repack(iso, directory, output):
    """Use original extents. Read only the gaps and metadata from the dump."""
    with open(iso, "rb") as src, open(output, "wb") as dst:
        files = listing(src)
        for item in files:
            if item.offset < dst.tell():
                raise ValueError(f"overlapping ISO extents at {item.name}")
            src.seek(dst.tell())
            copy_bytes(src, dst, item.offset - dst.tell())
            with (directory / item.name).open("rb") as payload:
                shutil.copyfileobj(payload, dst)
            if dst.tell() != item.offset + item.size:
                raise ValueError(f"{item.name}: size changed in fixed-layout build")
        src.seek(dst.tell())
        shutil.copyfileobj(src, dst)
        sectors, remainder = divmod(dst.tell(), SECTOR)
        if remainder:
            raise ValueError("partial ISO sector")
        dst.seek(PVD + 80)
        dst.write(_both(sectors))
        for item in files:
            dst.seek(item.record + 2)
            dst.write(_both(item.offset // SECTOR) + _both(item.size))
    return len(files)
