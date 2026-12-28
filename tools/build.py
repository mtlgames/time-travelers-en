"""python -X utf8 tools/build.py builds the English disc (tools/translate.py).

build() rebuilds the original disc without edits (phase 3, tests/test_identity.py)."""
import hashlib
import shutil
import tempfile
from itertools import groupby
from pathlib import Path

import check_rom
import cri
import disc
import pgd
import unpack

ROOT = Path(__file__).resolve().parents[1]
ISO = Path(unpack.ISO)
BUILD = ROOT / "build/time_travelers_en.iso"


def identical(original, rebuilt):
    """Compare even when sizes and timestamps agree, and report the first bad byte."""
    with original.open("rb") as a, rebuilt.open("rb") as b:
        while True:
            start = a.tell()
            left = a.read(1024 * 1024)
            right = b.read(1024 * 1024)
            if left != right:
                i = next((i for i, (x, y) in enumerate(zip(left, right)) if x != y),
                         min(len(left), len(right)))
                raise ValueError(f"{rebuilt.name} differs from {original.name} at {start + i:#x}")
            if not left:
                return


def write_entry(src, dst, entry, path):
    """An unchanged compressed entry retains its exact original bitstream."""
    src.seek(entry.off)
    if src.read(8) == b"CRILAYLA":
        src.seek(entry.off)
        stored = src.read(entry.csize)
        if unpack.unlayla(stored) != path.read_bytes():
            raise ValueError(f"{path}: compressed entry changed")
        dst.write(stored)
    else:
        with path.open("rb") as data:
            shutil.copyfileobj(data, dst)


def repack_cpk(archive, directory, output):
    """Recompute physical positions and every row's sizes, keeping shared extents shared."""
    with archive.open("rb") as src, output.open("wb") as dst:
        info, table, toc, entries = cri.read_tables(src)
        src.seek(0)
        disc.copy_bytes(src, dst, info["ContentOffset"])
        ordered = sorted(enumerate(entries), key=lambda row: row[1].off)
        for _, group in groupby(ordered, key=lambda row: row[1].off):
            rows = list(group)
            entry = rows[0][1]
            path = directory / cri.filename(entry)
            dst.write(bytes(-dst.tell() % info["Align"]))
            start = dst.tell()
            write_entry(src, dst, entry, path)
            stored_size = dst.tell() - start
            size = path.stat().st_size
            for alias in {directory / cri.filename(e) for _, e in rows} - {path}:
                identical(path, alias)
            for i, e in rows:
                if (stored_size, size) != (e.csize, e.size):
                    raise ValueError(f"{path}: size changed in fixed-layout build")
                toc.set(table, i, "FileOffset", start - info["TocOffset"])
                toc.set(table, i, "FileSize", stored_size)
                toc.set(table, i, "ExtractSize", size)
        if info.get("EtocOffset"):
            dst.write(bytes(-dst.tell() % info["Align"]))
            src.seek(info["EtocOffset"])
            disc.copy_bytes(src, dst, info["EtocSize"])
        dst.seek(info["TocOffset"])
        dst.write(table)
    return len(entries)


def roundtrip(archive, directory):
    rebuilt = archive.with_suffix(".rebuilt")
    count = repack_cpk(archive, directory, rebuilt)
    identical(archive, rebuilt)
    rebuilt.replace(archive)  # Only the private build tree, never work/extract or rom.
    return count


def rebuild_archives(directory, scratch):
    umd = directory / "PSP_GAME/USRDIR/TT1_PSP.CPK"
    unpack.unpack_cpk(umd, scratch / "umd")
    count = roundtrip(umd, scratch / "umd")
    print(f"UMD archive identical ({count} rows)", flush=True)

    mem = scratch / "tt1mem.cpk"
    pgd.decrypt(directory / "PSP_GAME/INSDIR/TT1MEM.DNS", mem)
    unpack.unpack_cpk(mem, scratch / "mem")
    stories = sorted((scratch / "mem/psp/cpk/separate").glob("*.cpk"))
    for story in stories:
        folder = scratch / "sep" / story.stem
        unpack.unpack_cpk(story, folder)
        count += roundtrip(story, folder)
    # Reuse the unchanged DNS wrapper only after the entire inner archive compares equal.
    count += roundtrip(mem, scratch / "mem")
    print(f"All {len(stories) + 2} CPKs identical ({count} rows)", flush=True)
    return len(stories) + 2, count


def build(output=BUILD):
    check_rom.check()
    output = Path(output)
    if output.resolve() == ISO.resolve():
        raise ValueError("refusing to overwrite the dump")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix="identity-") as tmp:
        scratch = Path(tmp)
        directory = scratch / "iso"
        disc.extract(ISO, directory)
        archives, rows = rebuild_archives(directory, scratch)
        image = scratch / "rebuilt.iso"
        files = disc.repack(ISO, directory, image)
        identical(ISO, image)
        with image.open("rb") as f:
            digest = hashlib.file_digest(f, "sha1").hexdigest()
        image.replace(output)
    print(f"{output} identical ({files} files), SHA-1 {digest}", flush=True)
    return files, archives, rows


if __name__ == "__main__":
    import translate
    translate.build()
