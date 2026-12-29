"""Phase 8 (QA in the emulator): film the built disc, and the gate over the results.

    python -X utf8 tools/phase8.py tour [PART ..] [--jobs 3]    film build/time_travelers_en.iso; no PART: all, in order
    python -X utf8 tools/phase8.py sheets                       contact sheets, the manifests of qa_gate.py, what to review
    python -X utf8 tools/phase8.py combine                      merge the per-part manifests into work/qa/manifest.tsv
    python -X utf8 tools/phase8.py                              the gate: exit 0 only when phase 8 is done

PARTS: lines (every story line), boxes (every other string in its own box), tips (every entry), art (scenes with redrawn
pictures), menus, scenes (tools/debug/scenes.tsv from a cold boot). Logs: work/qa/tour_<part>.log.
`sheets` writes work/qa/chunks_<manifest>/*.txt, the sheets without a verdict. Have them reviewed one by one:
    python -X utf8 tools/skill.py vqa.py codex work/qa/chunks_*/*.txt --verdicts work/qa/verdicts --batch 1 --jobs 8
Look at every "issue" yourself; fix it, or write a later line `id<TAB>ok<TAB>reason` to work/qa/verdicts/judged.tsv.

The gate: the disc boots; the string viewers have shown every string as it is now, without a problem; centred text is in
the middle of its box; every sheet of the disc as it is now has an "ok" or "fixed" verdict; every string was drawn by the
game or has its reason in docs/text_unshown.tsv."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.path.append(str(Path(__file__).resolve().parent / "debug"))
import contact  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
ISO, QA = "build/time_travelers_en.iso", ROOT / "work/qa"
DEBUG = "tools/debug/"
PARTS = {
    "scenes": [DEBUG + "warp.py", "regen", DEBUG + "scenes.tsv", "--iso", ISO, "--out", "work/qa/scenes"],
    "menus": [DEBUG + "menutour.py"],
    "art": [DEBUG + "arttour.py", "--shots", "120"],
    "tips": [DEBUG + "tips.py"],
    "boxes": [DEBUG + "boxview.py"],
    "lines": [DEBUG + "viewer.py"],
}
SHEETS = {  # manifest: folder of its sheets
    "strings": "work/qa/sheets", "art": "work/qa/art/sheets", "menus": "work/qa/menus/sheets", "tips": "work/qa/tips/sheets",
    "scenes": "work/qa/scenes/sheets"}


def tour(parts, jobs):
    failed = 0
    for part in parts or PARTS:
        with (QA / f"tour_{part}.log").open("w", encoding="utf-8") as log:
            code = subprocess.run(PY + PARTS[part] + ["--jobs", str(jobs)], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log,
                                  stderr=subprocess.STDOUT).returncode
        print(f"{part}: exit {code}", flush=True)
        failed += code != 0
    return failed


def sheets():
    failed = subprocess.run(PY + [DEBUG + "sheets.py"], cwd=ROOT).returncode
    contact.sheets(QA / "tips/shots", QA / "tips/sheets", "tips", None, cols=3, rows=4, zoom=1)
    contact.sheets(QA / "scenes", QA / "scenes/sheets", "scenes", None, cols=4, rows=5, zoom=1)
    for name, folder in SHEETS.items():
        failed |= skill("qa_gate.py", "init", f"work/qa/{name}.manifest.tsv", folder, "--glob", "*.png", "--build", ISO)
        skill("qa_gate.py", "todo", f"work/qa/{name}.manifest.tsv", "work/qa/verdicts", "--size", "12",
              "--out-dir", f"work/qa/chunks_{name}")
    failed |= combine()
    return failed


def combine():
    """Merge per-part manifests into work/qa/manifest.tsv so qa_gate.py and release hooks see every visual-QA sheet."""
    rows, seen, builds, oks, waives = [], set(), [], set(), []
    ok_path = QA / "manifest.tsv.ok"
    if ok_path.exists():
        oks.update(ok_path.read_text(encoding="utf-8").split())
    for name in SHEETS:
        mp = QA / f"{name}.manifest.tsv"
        if not mp.exists():
            print(f"combine: missing {mp.relative_to(ROOT).as_posix()}", file=sys.stderr)
            return 1
        for line in mp.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            sid = line.split("\t", 1)[0]
            if sid in seen:
                print(f"combine: duplicate sheet id {sid!r} in {name}", file=sys.stderr)
                return 1
            seen.add(sid)
            rows.append(line)
        bp = QA / f"{name}.manifest.tsv.build"
        if bp.exists():
            builds.append(bp.read_text(encoding="utf-8").strip().split("\t", 1))
        op = QA / f"{name}.manifest.tsv.ok"
        if op.exists():
            oks.update(op.read_text(encoding="utf-8").split())
        wp = QA / f"{name}.manifest.tsv.waive"
        waives.append(wp.read_text(encoding="utf-8").strip() if wp.exists() else None)
    if builds and len({rel for _, rel in builds}) > 1:
        print("combine: per-part .build files name different images", file=sys.stderr)
        return 1
    (QA / "manifest.tsv").write_text("\n".join(rows) + ("\n" if rows else ""), encoding="utf-8", newline="\n")
    if builds:
        (QA / "manifest.tsv.build").write_text(f"{builds[0][0]}\t{builds[0][1]}\n", encoding="utf-8", newline="\n")
    if oks:
        ok_path.write_text("\n".join(sorted(oks)) + "\n", encoding="utf-8", newline="\n")
    waive_path = QA / "manifest.tsv.waive"
    if waives and waives[0] and len(set(waives)) == 1:
        waive_path.write_text(waives[0] + "\n", encoding="utf-8", newline="\n")
    elif waive_path.exists():
        waive_path.unlink()
    print(f"work/qa/manifest.tsv: {len(rows)} sheets from {len(SHEETS)} manifests")
    return 0


def skill(*args):
    return subprocess.run(PY + ["tools/skill.py", *args], cwd=ROOT, stdin=subprocess.DEVNULL).returncode


def run(name, *cmd):
    p = subprocess.run(PY + list(cmd), cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    print(f"== {name}: {'ok' if p.returncode == 0 else f'FAIL ({p.returncode})'}", flush=True)
    if p.returncode:
        print("\n".join((p.stdout + p.stderr).strip().splitlines()[-30:]), flush=True)
    return p.returncode != 0


def covered():
    """textcover.py over the logs of the three viewers, each with the string numbers of its own run."""
    with tempfile.TemporaryDirectory() as tmp:
        for part in ("lines", "boxes", "tips"):
            (Path(tmp) / part).mkdir()
            for name in ("log.txt", "strings.tsv"):
                shutil.copy(QA / part / name, Path(tmp) / part / name)
        return run("every string shown", "tools/skill.py", "textcover.py", tmp, "work/qa/lines/strings.tsv",
                   "--waive", "docs/text_unshown.tsv")


def gate():
    failed = run("smoke", "tools/smoke.py", ISO)
    failed |= run("story lines", DEBUG + "viewer.py", "--check")
    failed |= run("other strings", DEBUG + "boxview.py", "--check")
    failed |= run("centred text", DEBUG + "centred.py")
    for name in SHEETS:
        failed |= run(f"visual QA: {name}", "tools/skill.py", "qa_gate.py", "check", f"work/qa/{name}.manifest.tsv",
                      "work/qa/verdicts")
    failed |= run("visual QA: all", "tools/skill.py", "qa_gate.py", "check", "work/qa/manifest.tsv",
                  "work/qa/verdicts")
    return failed | covered()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="?", choices=("tour", "sheets", "combine", "gate"), default="gate")
    ap.add_argument("parts", nargs="*", metavar="PART")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    if set(a.parts) - set(PARTS):
        ap.error(f"parts: {', '.join(PARTS)}")
    fn = {"tour": lambda: tour(a.parts, a.jobs), "sheets": sheets, "combine": combine, "gate": gate}[a.what]
    return int(bool(fn()))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
