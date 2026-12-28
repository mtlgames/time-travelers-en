"""Phase 7 done-when in one command, exit 0 only when all of it holds:

    python -X utf8 tools/phase7.py

- tools/check.py: every test, and tools/batches.py check and lint (boxes, control codes, glossary)
- docs/polish.md has no unticked line
- the English disc builds with text, font, code patches, graphics and movies
- nothing changed on it but what the build meant to change: the program as read back from the disc (allowed ranges and
  write log), the image around the replaced files, every member of every archive, the code lines of the Lua
  (tools/disc_check.py)
- the TT Phone messages in the built Lua fit their two rows
- no Japanese is left in the finished text but what tools/jp_known.tsv explains (tools/jp_scan.py)
- it boots to the title menu"""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import cri
import disc
import disc_check
import edited_disc
import jp_scan
import layout
import marker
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


def compare_archive(label, old, new, changes, code, charts, nested=None):
    """Every member equals the original unless it is in changes; then it equals the change. code: the changed code
    lines of every Lua member are added to it. charts: {path: writes} of the flow charts, which are also compared
    with the original record by record; a checked one is taken out."""
    a, b = members(old), members(new)
    bad = [f"{label}: members differ in name: {sorted(a.keys() ^ b.keys())[:5]}"] if a.keys() != b.keys() else []
    for name in a.keys() & b.keys():
        if nested and name in nested:
            bad += compare_archive(f"{label}/{name}", a[name], b[name], nested[name], code, charts)
        elif name.endswith(".flo") and b[name] != a[name]:
            writes = charts.pop(f"{label}/{name}", None)
            if writes is None:
                bad.append(f"{label}/{name}: a changed chart without a write log")
            else:
                bad += disc_check.chart_problems(f"{label}/{name}", a[name], b[name], writes)
            if b[name] != changes.get(name):
                bad.append(f"{label}/{name}: not the built file")
        elif b[name] != changes.get(name, a[name]):
            bad.append(f"{label}/{name}: {'not the built file' if name in changes else 'changed, not meant to'}")
        elif b[name] != a[name] and name.endswith((".lua", ".qte")):
            changed, problems = disc_check.code_changes(label.removeprefix("mem/psp/cpk/separate/") + "/" + name,
                                                        a[name], b[name])
            code += changed
            bad += problems
    bad += [f"{label}: {name} is not in the archive" for name in changes if name not in a]
    return bad


def pinned_problems(code):
    """code: ["label/member<TAB>±line"] from the disc; labels are turned into the paths of tools/code_edits.txt."""
    seen = {}
    for line in code:
        name, change = line.split("\t", 1)
        # mem/psp/... stays; a story archive mem/psp/cpk/separate/TTP.cpk/psp/... is sep/TTP/psp/...
        name = "sep/" + name.replace(".cpk/", "/", 1) if name.split("/")[0].endswith(".cpk") else name
        seen.setdefault(name, []).append(f"{name}\t{change}")
    want = disc_check.pinned()
    return [f"code: {name}: the changed lines are not those of tools/code_edits.txt" for name in sorted(seen.keys() | want)
            if seen.get(name) != want.get(name)]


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


def executable(image, tmp):
    """The program on a disc, decrypted."""
    import pyeboot
    signed, plain = tmp / "EBOOT.BIN", tmp / "EBOOT.ELF"
    signed.write_bytes(disc_file(image, edited_disc.BOOT))
    pyeboot.decrypt(str(signed), str(plain))
    return plain.read_bytes()


def program_outside(built, changes, log):
    """Problems with the program as read back from the built disc, against the original disc's."""
    with tempfile.TemporaryDirectory() as tmp:
        original = executable(ORIGINAL, Path(tmp))
        new = executable(built, Path(tmp))
    bad = disc_check.program_problems(original, new[:len(original)], disc_check.ranges(), log)
    if new[:len(changes["EBOOT.ELF"])] != changes["EBOOT.ELF"] or any(new[len(original):]):
        bad.append("program: the disc's is not the built one")
    if (translate.DATA / "EBOOT.ELF").read_bytes() != original:
        bad.append("program: work/extract/EBOOT.ELF is not the original's (tools/unpack.py)")
    return bad


def outside(built, changes, charts):
    """Problems with what the build changed, the program aside."""
    unchecked = dict(charts)
    by_group = {}
    for path, data in changes.items():
        if path != "EBOOT.ELF":
            group, member = path.split("/psp/")
            by_group.setdefault(group, {})["psp/" + member] = data
    bad = disc_check.image_problems(ORIGINAL, built, {edited_disc.UMD, edited_disc.DNS, edited_disc.BOOT})
    code = []
    bad += compare_archive("umd", disc_file(ORIGINAL, edited_disc.UMD), disc_file(built, edited_disc.UMD),
                           by_group.pop("umd", {}), code, unchecked)
    mem = by_group.pop("mem", {})
    nested = {"psp/cpk/separate/" + Path(g).name + ".cpk": files for g, files in by_group.items()}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        a = install(disc_file(ORIGINAL, edited_disc.DNS), tmp)
        b = install(disc_file(built, edited_disc.DNS), tmp)
    bad += compare_archive("mem", a, b, mem, code, unchecked, nested) + pinned_problems(code)
    return bad + [f"{name}: the chart was not found changed on the disc" for name in unchecked]


def advance_problems(built):
    """The widths every row was measured with are those of the fonts the disc carries."""
    fonts = {name: data for name, data in built.items() if name.endswith(".xf")}
    measured = layout.measure(fonts)
    return [f"advances: tools/advances.json {face} is not the built font's (tools/layout.py advances)"
            for face, font in measured.items() if layout.tables()[face] != font]


def dialog_problems(built):
    """The TT Phone messages as they are in the built zan_define.lua: inserted, in two rows that fit."""
    data = built["sep/TTP/psp/script/lua/phone/zan_define.lua"]
    bad, seen = [], set()
    for path in sorted((ROOT / "script").rglob("*.json")):
        for e in json.loads(path.read_bytes())["entries"]:
            if e["id"] not in marker.PHONE_DIALOG:
                continue
            seen.add(e["id"])
            text = translate.english(e)
            rows = text.split("\\\\n" if e["form"] == "char" else "\\n")
            if b'"' + translate.encode(e, text, (translate.DATA / "sep/TTP/psp/script/lua/phone/zan_define.lua")
                                       .read_bytes()) + b'"' not in data:
                bad.append(f"dialog: {e['id']} is not in the built Lua as composed")
            if len(rows) > layout.ROWS["phone_dialog"] or any(
                    layout.pixels(r, "phone_dialog") > layout.room("phone_dialog") for r in rows):
                bad.append(f"dialog: {e['id']} does not fit its {layout.ROWS['phone_dialog']} rows: {rows}")
    return bad + [f"dialog: {key} is not in script/" for key in marker.PHONE_DIALOG - seen]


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


def report(name, bad):
    print(f"== {name}: {'FAIL' if bad else 'ok'}", *bad[:30], sep="\n", flush=True)
    return bool(bad)


def main():
    failed = run("tests, script check and lint", "tools/check.py")
    failed |= report("polish", unticked())
    log, charts = [], {}
    changes = translate.build(log=log, charts=charts)
    failed |= report("program", program_outside(translate.ISO, changes, log))
    failed |= report("disc", outside(translate.ISO, changes, charts))
    failed |= report("advances", advance_problems(changes))
    failed |= report("dialogs", dialog_problems(changes))
    failed |= report("japanese", jp_scan.problems(jp_scan.found(changes), jp_scan.known()))
    failed |= run("smoke", "tools/smoke.py", str(translate.ISO))
    return failed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
