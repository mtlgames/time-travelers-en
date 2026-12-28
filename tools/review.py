"""Run the translation reviews through the review agent (D7: codex), several at once, skipping reviews already done.

    python -X utf8 tools/review.py batches [bNNN ...] [--jobs 5]   work/review/bNNN.txt (pairs) -> bNNN.md (report)
    python -X utf8 tools/review.py story [NN ...] [--jobs 5]       work/qa/story/chapters/NN_*.txt -> work/qa/story/reports/
    python -X utf8 tools/review.py verdicts [NN ...]               reports -> work/qa/story/verdicts/ for qa_gate.py check

After text changes: `batches.py chapters`, `skill.py qa_gate.py init work/qa/story/manifest.tsv work/qa/story/chapters --glob
"*.txt"`, `review.py story` (reviews only what changed), judge with findings.py, then those first two again and `verdicts`.
It lists chapters that changed after their review; name them only when the changes are that review's findings.

Everything the reviewer needs goes in the prompt: it cannot open files. A batch report is kept while the pairs file it was
made from is unchanged. A story report is kept while its chapter is unchanged.
"""
import argparse
import concurrent.futures as cf
import hashlib
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = [sys.executable, "-X", "utf8"]
SPEC = "codex"
LIMIT = 420  # seconds; a review takes 25 to 100


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def prompt(brief, name, text):
    parts = [f"# Your brief\n\n{read(brief)}",
             "# Your inputs\n\nEvery input the brief names is below, whole. Do not run commands or open files.",
             f"## glossary.md\n\n{read('glossary.md')}", f"## docs/style-reference.md\n\n{read('docs/style-reference.md')}",
             f"## docs/synopsis.md\n\n{read('docs/synopsis.md')}", f"## {name}\n\n{text}",
             "Now read all of the last file and return only the report."]
    return "\n\n".join(parts)


def review(brief, source, report):
    text = source.read_text(encoding="utf-8")
    digest = hashlib.sha1(text.encode()).hexdigest()
    stamp = report.with_suffix(".sha1")
    if report.exists() and stamp.exists() and stamp.read_text() == digest:
        return f"{source.stem}: kept"
    start = time.time()
    report.unlink(missing_ok=True)
    p = subprocess.Popen(PY + [str(ROOT / "tools/skill.py"), "review_agent.py", SPEC, "--out", str(report)], cwd=ROOT,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        r = subprocess.CompletedProcess(p.args, None, *p.communicate(prompt(brief, source.name, text).encode("utf-8"), LIMIT))
        r.returncode = p.returncode
    except subprocess.TimeoutExpired:  # the agent sometimes writes its report and never exits
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        r = subprocess.CompletedProcess(p.args, 0, b"", b"")
    if not report.exists() or "# Assessment" not in report.read_text(encoding="utf-8"):
        return f"{source.stem}: FAILED no whole report {r.stderr.decode('utf-8', 'replace')[-300:]}"
    if r.returncode:
        return f"{source.stem}: FAILED {r.stderr.decode('utf-8', 'replace')[-300:]}"
    stamp.write_text(digest)
    report.with_suffix(".src").write_text(text, encoding="utf-8", newline="\n")  # what was reviewed (coverage.py)
    return f"{source.stem}: {time.time() - start:.0f} s"


def verdicts(fixed):
    """Verdict files for the story gate; True when a chapter changed after its review and isn't in `fixed`."""
    story, left = ROOT / "work/qa/story", []
    for path in sorted((story / "chapters").glob("*.txt")):
        report, out = story / "reports" / f"{path.stem}.md", story / "verdicts" / f"{path.stem}.tsv"
        stamp = report.with_suffix(".sha1")
        digest = hashlib.sha1(path.read_text(encoding="utf-8").encode()).hexdigest()
        if stamp.exists() and stamp.read_text() == digest and path.stem[:2] not in fixed:
            subprocess.run(PY + [str(ROOT / "tools/skill.py"), "qa_gate.py", "verdict", str(report), str(out)], cwd=ROOT, check=True)
        elif path.stem[:2] in fixed:
            out.parent.mkdir(exist_ok=True)
            out.write_text(f"{path.stem}\tfixed\treviewed, then its findings were applied\n", encoding="utf-8", newline="\n")
        else:
            left.append(path.stem[:2])
    print("changed since the review:", " ".join(left) or "none")
    return bool(left)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=("batches", "story", "verdicts"))
    ap.add_argument("names", nargs="*")
    ap.add_argument("--jobs", type=int, default=5)
    a = ap.parse_args()
    if a.kind == "verdicts":
        sys.exit(verdicts(a.names))
    work = []
    if a.kind == "batches":
        out = ROOT / "work/review"
        out.mkdir(parents=True, exist_ok=True)
        for name in a.names or sorted(p.stem for p in (ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv")):
            pairs = out / f"{name}.txt"
            if not pairs.exists():  # a pairs file marks what was reviewed: `batches.py fix --since` compares with it
                subprocess.run(PY + [str(ROOT / "tools/batches.py"), "pairs", name, "--out", str(pairs)], cwd=ROOT, check=True,
                               capture_output=True)
            work.append(("docs/reviewer-brief.md", pairs, out / f"{name}.md"))
    else:
        out = ROOT / "work/qa/story/reports"
        out.mkdir(parents=True, exist_ok=True)
        for path in sorted((ROOT / "work/qa/story/chapters").glob("*.txt")):
            if not a.names or path.stem[:2] in a.names:
                work.append(("docs/story-reviewer-brief.md", path, out / f"{path.stem}.md"))
    failed = 0
    with cf.ThreadPoolExecutor(a.jobs) as pool:
        for done in cf.as_completed([pool.submit(review, *w) for w in work]):
            print(done.result(), flush=True)
            failed += "FAILED" in done.result()
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
