"""Is every line of the script reviewed as it stands, and every serious finding dealt with? (part of tools/phase6.py)

The ids that need a review come from the script, not from the files that happen to be there. A review is a batch pairs
file (work/review/bNNN.txt, or dNNN.txt for later changes) with its report, or a story chapter with its report.

A line passes when its English is what a review saw, or a finding named it (the change is that finding's fix).
A Critical or Important finding passes when its line changed since that review, or docs/review-dismissed.tsv
(report, id, reason) says why it stays. A story report of a chapter that changed afterwards needs the copy of what it
reviewed (reports/NN.src, kept by review.py)."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

import batches
import findings

ROOT = Path(__file__).resolve().parents[1]
DISMISSED = ROOT / "docs/review-dismissed.tsv"
STORY = ROOT / "work/qa/story"
SERIOUS = ["critical", "important"]


def lines(path):
    """{id: English} of a pairs or chapter file: `>> id | ...` and the indented line below it."""
    out, name = {}, None
    for line in path.read_text(encoding="utf-8").split("\n"):
        if line.startswith(">> "):
            name = line[3:].split(" | ")[0]
        else:
            if name and line.startswith("   ") and line.strip() != "...":
                out[name] = line[3:]
            name = None
    return out


def whole(report, source):
    """The report finished, and it is the report of this file."""
    stamp = report.with_suffix(".sha1")
    return (report.exists() and "# Assessment" in report.read_text(encoding="utf-8") and stamp.exists()
            and stamp.read_text() == hashlib.sha1(source.read_text(encoding="utf-8").encode()).hexdigest())


def dismissed():
    out = set()
    for line in DISMISSED.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            report, name, reason = line.split("\t")
            if reason.strip():
                out.add((report, name))
    return out


def required():
    """{id: English now} of every line that is translated on its own and so must have been reviewed."""
    return {e["id"]: e["en"] for _, _, entries in batches.docs() for e in entries
            if batches.japanese(e) and batches.firsts()[batches.same(e)] == e["id"]}


def unhandled(report, saw, now, stays, named):
    bad = []
    for name, reason, _ in findings.findings(report, SERIOUS):
        if name is None:
            bad.append(f"review: {report.stem} has a finding with no id: {reason[:80]}")
        elif name in saw and saw[name] == now.get(name, saw[name]) and (report.stem, name) not in stays:
            bad.append(f"review: {report.stem} {name}: neither changed nor dismissed")
    named.update(name for name, _, _ in findings.findings(report, SERIOUS + ["minor"]) if name)
    return bad


def stale_chapters():
    """The stored chapters against the chapters of the script as it is."""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/batches.py"), "chapters", "--out", tmp],
                       cwd=ROOT, check=True, capture_output=True)
        made = {p.name: p.read_bytes() for p in Path(tmp).glob("*.txt")}
    kept = {p.name: p.read_bytes() for p in (STORY / "chapters").glob("*.txt")}
    return [f"story: chapter {name} is not the script as it is (batches.py chapters)"
            for name in sorted(made.keys() | kept.keys()) if made.get(name) != kept.get(name)]


def problems():
    now = {e["id"]: e["en"] for _, _, entries in batches.docs() for e in entries}
    need, stays, named = required(), dismissed(), set()
    bad, saw, seen_now = stale_chapters(), {}, set()

    for pairs in sorted((ROOT / "work/review").glob("[bd][0-9][0-9][0-9].txt")):
        report = pairs.with_suffix(".md")
        if not whole(report, pairs):
            bad.append(f"review: no whole, current report for {pairs.stem}")
            continue
        read = lines(pairs)
        saw.update(read)
        bad += unhandled(report, read, now, stays, named)

    chapters = sorted((STORY / "chapters").glob("*.txt"))
    if not chapters:
        bad.append("story: no chapters")
    for chapter in chapters:
        report = STORY / "reports" / f"{chapter.stem}.md"
        current, kept = lines(chapter), report.with_suffix(".src")
        if whole(report, chapter):
            source = chapter
            seen_now.update(current.items())
        elif kept.exists() and whole(report, kept):
            source = kept
        else:
            bad.append(f"story: no whole report of {chapter.stem} as reviewed")
            continue
        read = lines(source)
        bad += unhandled(report, read, now, stays, named)
        seen_now.update((k, v) for k, v in current.items() if read.get(k) == v)

    for name, en in need.items():
        if name not in saw:
            bad.append(f"review: {name} was never reviewed")
        elif saw[name] != en and (name, en) not in seen_now and name not in named:
            bad.append(f"review: {name} changed after its review")
    return bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    found = problems()
    print(*found, f"{len(found)} problems", sep="\n")
    sys.exit(bool(found))
