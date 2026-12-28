"""Independent checks of what the English disc changes (tools/phase7.py). Nothing here uses the builder's buffers as the
proof of themselves:

- the program: only the ranges of tools/eboot_ranges.txt differ from the original, and each change is one logged write
- the image: outside the replaced files, their directory records and the volume size, every byte is the original's
- Lua code: apart from text, only the lines pinned in tools/code_edits.txt differ

    python -X utf8 tools/disc_check.py pin     rewrite tools/code_edits.txt from a build of script/; read the diff"""
import difflib
from pathlib import Path
import sys

import disc
import romdiff
import text_literals
import text_pools

ROOT = Path(__file__).resolve().parents[1]
RANGES = ROOT / "tools/eboot_ranges.txt"
PINNED = ROOT / "tools/code_edits.txt"
CHUNK = 1 << 20
CHART_TITLE = 92  # bytes of a chart record's title slot


def ranges():
    out = []
    for line in RANGES.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            lo, hi = line.split("\t")[0].split("-")
            out.append(range(int(lo, 16), int(hi, 16) + 1))
    return out


def program_problems(original, built, allowed, writes):
    """original, built: the decrypted executables. writes: [(offset, original bytes, new bytes, writer)]."""
    if len(original) != len(built):
        return [f"program: {len(built)} bytes, the original has {len(original)}"]
    bad = [f"program, outside the allowed ranges: {e}" for e in romdiff.check(original, built, allowed, [])[0]]
    bad += [f"program, against the write log: {e}" for e in romdiff.check(original, built, [], writes)[0]]
    bad += [f"program: the write of {by} at {at:#x} leaves the allowed ranges" for at, old, _, by in writes
            if not any(r.start <= at and at + len(old) <= r.stop for r in allowed)]
    return bad


def chart_problems(name, original, built, writes):
    """A flow chart is written in place: only the title slots of the original's records may differ (the event id starts
    right after), and only by the logged writes."""
    if len(original) != len(built):
        return [f"{name}: {len(built)} bytes, the original has {len(original)}"]
    slots = [range(s.offset, s.offset + CHART_TITLE) for s in text_pools.chart(original)]
    bad = [f"{name}, outside the title slots: {e}" for e in romdiff.check(original, built, slots, [])[0]]
    bad += [f"{name}, against the write log: {e}" for e in romdiff.check(original, built, [], writes)[0]]
    return bad


def blank(chunk, base, spans):
    for lo, hi in spans:
        lo, hi = max(lo - base, 0), min(hi - base, len(chunk))
        if lo < hi:
            chunk[lo:hi] = bytes(hi - lo)


def image_problems(original, built, replaced):
    """The ISO around the replaced files (their content is checked by whoever knows their format)."""
    with open(original, "rb") as a, open(built, "rb") as b:
        old = {e.name: e for e in disc.listing(a)}
        new = {e.name: e for e in disc.listing(b)}
        if old.keys() != new.keys():
            return ["disc: the file list differs"]
        bad, spans = [], [(disc.PVD + 80, disc.PVD + 88)]
        length = b.seek(0, 2)
        for name, e in new.items():
            if e.record != old[name].record:
                bad.append(f"disc: the directory record of {name} moved")
            if e.offset % disc.SECTOR or e.offset + e.size > length:
                bad.append(f"disc: {name} has a bad extent")
            if name in replaced:
                spans += [(e.offset, e.offset + e.size), (e.record + 2, e.record + 18)]
                b.seek(e.record + 2)
                if b.read(16) != disc._both(e.offset // disc.SECTOR) + disc._both(e.size):
                    bad.append(f"disc: the two byte orders of {name}'s record differ")
            elif (e.offset, e.size) != (old[name].offset, old[name].size):
                bad.append(f"disc: {name} moved or changed size")
        order = sorted(new.values(), key=lambda e: e.offset)
        bad += [f"disc: {x.name} and {y.name} overlap" for x, y in zip(order, order[1:]) if x.offset + x.size > y.offset]
        b.seek(disc.PVD + 80)
        if length % disc.SECTOR or b.read(8) != disc._both(length // disc.SECTOR):
            bad.append("disc: the volume size is not the image's")
        if length < a.seek(0, 2):
            bad.append("disc: the image got shorter")
        a.seek(0)
        b.seek(0)
        base = 0
        while chunk := b.read(CHUNK):
            was = a.read(len(chunk)).ljust(len(chunk), b"\0")  # appended space is padding outside the new files
            if was != chunk:
                was, chunk = bytearray(was), bytearray(chunk)
                blank(was, base, spans)
                blank(chunk, base, spans)
                if was != chunk:
                    at = next(i for i, (x, y) in enumerate(zip(was, chunk)) if x != y)
                    bad.append(f"disc: byte {base + at:#x} changed, outside every replaced file and record")
                    break
            base += len(chunk)
    return bad


def skeleton(data):
    """(code lines with every string emptied, the strings of each line, the code lines as they are)."""
    source = data.decode("cp932")
    lines, strings, cursor = [""], [[]], 0

    def add(text):
        first, *rest = text.split("\n")
        lines[-1] += first
        lines.extend(rest)
        strings.extend([] for _ in rest)

    for m in text_literals.TOKEN.finditer(source):
        add(source[cursor:m.start()])
        cursor = m.end()
        if m["comment"]:
            add(m[0])
        elif m["args"] is not None:
            strings[-1].append(text_literals.char_bytes(m["args"].encode()).decode("cp932"))
            add("string.char()")
        else:
            strings[-1].append(m["literal"])
            add('""')
    add(source[cursor:])
    return lines, strings, source.split("\n")


def code_changes(name, old, new):
    """(["name<TAB>-line" or "+line" of every changed code line], [other problems]). A string that held Japanese is
    text and may differ; any other string must be the original's."""
    a, b = skeleton(old), skeleton(new)
    changed, bad = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a[0], b[0], autojunk=False).get_opcodes():
        if tag == "equal":
            bad += [f"{name}: line {j + 1}: a string that is not text changed" for i, j in zip(range(i1, i2), range(j1, j2))
                    if any(x != y and x.isascii() for x, y in zip(a[1][i], b[1][j]))]
        else:
            changed += [f"{name}\t-{line.strip()}" for line in a[2][i1:i2]]
            changed += [f"{name}\t+{line.strip()}" for line in b[2][j1:j2]]
    return changed, bad


def pinned():
    out = {}
    for line in PINNED.read_text(encoding="utf-8").split("\n"):
        if line and not line.startswith("#"):
            out.setdefault(line.split("\t")[0], []).append(line)
    return out


def pin():
    import patches
    import translate
    changes, said = translate.texts()
    patches.code(changes, lambda name: (translate.DATA / name).read_bytes(), said)
    out = []
    for name, data in sorted(changes.items()):
        if name.endswith((".lua", ".qte")):
            changed, bad = code_changes(name, (translate.DATA / name).read_bytes(), data)
            if bad:
                sys.exit("\n".join(bad))
            out += changed
    head = "# Every code line the build changes (text aside): file, then -original and +built (tools/disc_check.py pin).\n"
    PINNED.write_text(head + "".join(line + "\n" for line in out), encoding="utf-8", newline="\n")
    print(f"{len(out)} lines pinned")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1:] != ["pin"]:
        sys.exit(__doc__)
    pin()
