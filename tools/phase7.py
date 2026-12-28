"""Phase 7 done-when in one command, exit 0 only when all of it holds:

    python -X utf8 tools/phase7.py

- tools/check.py: every test, and tools/batches.py check and lint (boxes, control codes, glossary)
- docs/polish.md has no unticked line
- the English disc builds with text, font, code patches, graphics and movies
- nothing changed on it but what the build meant to change (every disc file, and every member of every archive)
- it boots to the title menu"""
import io
from pathlib import Path
import subprocess
import sys
import tempfile

import cri
import disc
import edited_disc
import pgd
import translate
from unpack import unlayla

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
ORIGINAL = ROOT / "rom/Time Travelers.iso"


def members(data):
    """{name: unpacked bytes} of a CPK."""
    out = {}
    for e in cri.read_tables(io.BytesIO(data))[3]:
        stored = data[e.off:e.off + e.csize]
        out[cri.filename(e)] = unlayla(stored) if e.csize < e.size else stored
    return out


def compare_archive(label, old, new, changes, nested=None):
    """Every member equals the original unless it is in changes; then it equals the change."""
    a, b = members(old), members(new)
    bad = [f"{label}: members differ in name: {sorted(a.keys() ^ b.keys())[:5]}"] if a.keys() != b.keys() else []
    for name in a.keys() & b.keys():
        if nested and name in nested:
            bad += compare_archive(f"{label}/{name}", a[name], b[name], nested[name])
        elif b[name] != changes.get(name, a[name]):
            bad.append(f"{label}/{name}: {'not the built file' if name in changes else 'changed, not meant to'}")
    bad += [f"{label}: {name} is not in the archive" for name in changes if name not in a]
    return bad


def disc_file(image, name):
    with image.open("rb") as f:
        e = next(e for e in disc.listing(f) if e.name == name)
        f.seek(e.offset)
        return f.read(e.size)


def install(data, tmp):
    """The CPK inside a data-install file."""
    source = tmp / "in.dns"
    source.write_bytes(data)
    out = tmp / "out.cpk"
    pgd.decrypt(source, out)
    return out.read_bytes()


def outside(built, changes):
    """Problems with what the build changed."""
    by_group = {}
    for path, data in changes.items():
        if path != "EBOOT.ELF":
            group, member = path.split("/psp/")
            by_group.setdefault(group, {})["psp/" + member] = data
    with ORIGINAL.open("rb") as a, built.open("rb") as b:
        old, new = disc.listing(a), {e.name: e for e in disc.listing(b)}  # by name: a grown file moves
        if sorted(e.name for e in old) != sorted(new):
            return ["disc: the file list differs"]
        meant = {edited_disc.UMD, edited_disc.DNS} | ({edited_disc.BOOT} if "EBOOT.ELF" in changes else set())
        bad = []
        for x in old:
            y = new[x.name]
            if x.name in meant:
                continue
            a.seek(x.offset)
            b.seek(y.offset)
            if x.size != y.size or a.read(x.size) != b.read(y.size):
                bad.append(f"disc: {x.name} changed, not meant to")
    bad += compare_archive("umd", disc_file(ORIGINAL, edited_disc.UMD), disc_file(built, edited_disc.UMD),
                           by_group.pop("umd", {}))
    mem = by_group.pop("mem", {})
    nested = {"psp/cpk/separate/" + Path(g).name + ".cpk": files for g, files in by_group.items()}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        a = install(disc_file(ORIGINAL, edited_disc.DNS), tmp)
        b = install(disc_file(built, edited_disc.DNS), tmp)
    return bad + compare_archive("mem", a, b, mem, nested)


def unticked():
    lines = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
    return [f"polish: {line[6:90]}" for line in lines if line.startswith("- [ ]")]


def run(name, *cmd):
    p = subprocess.run(PY + list(cmd), cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(f"== {name}: {'ok' if p.returncode == 0 else f'FAIL ({p.returncode})'}")
    if p.returncode:
        print("\n".join((p.stdout + p.stderr).strip().splitlines()[-30:]), flush=True)
    return p.returncode != 0


def main():
    failed = run("tests", "tools/check.py")
    failed |= run("text", "tools/batches.py", "check") | run("lint", "tools/batches.py", "lint")
    bad = unticked()
    print(f"== polish: {'FAIL' if bad else 'ok'}", *bad, sep="\n")
    failed |= bool(bad)
    changes = translate.build()
    bad = outside(translate.ISO, changes)
    print(f"== disc: {'FAIL' if bad else 'ok'}", *bad[:30], sep="\n", flush=True)
    failed |= bool(bad)
    failed |= run("smoke", "tools/smoke.py", str(translate.ISO))
    return failed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
