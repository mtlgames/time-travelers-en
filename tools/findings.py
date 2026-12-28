"""The review reports as one list to judge: what each finding wants, beside the English as it stands.

    python -X utf8 tools/findings.py REPORT.md ... [--level critical,important|minor] [--over MINE.tsv] --out FILE

FILE gets, for each finding, `id<TAB>suggested English` below comment lines with the reason and the current English.
Lines that don't parse are listed at the end as `#?` and need reading. Write your own rulings to MINE.tsv, as `id<TAB>your
wording` or `id<TAB>-` (the line stays as it is; ids without a finding are added), run it again with --over, which writes the
plain list, then `batches.py fix FILE --since none`.
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
ID = re.compile(r"^(?:[-*]\s+)?(?:\[\s?\]\s*)?(?:\*\*)?`?((?:[A-Za-z0-9_./]+?)(?:\.[a-z]+)*:[0-9A-Za-z_]+)`?(?:\*\*)?\s*(?:[-–—:|]|$)")


def english():
    """{id: English} of the whole script."""
    out = {}
    for path in (ROOT / "script").rglob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data if isinstance(data, list) else data.get("entries") or data.get("strings") or []
        for row in rows:
            if isinstance(row, dict) and "id" in row:
                out[row["id"]] = row.get("en") or ""
    return out


def findings(path, levels):
    """(id, reason, suggestion or None) of a report's findings on those levels."""
    level = None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        head = re.match(r"^#+\s*\**(Critical|Important|Minor|Assessment|Issues)", line, re.I)
        if head:
            level = head[1].lower()
            continue
        if level not in levels or not line.strip() or re.match(r"^\s*[-*]?\s*None\b", line):
            continue
        found = ID.match(line.strip())
        if not found:
            yield None, line.strip(), None
            continue
        rest = line.strip()[found.end():].strip()
        parts = re.split(r" [-–] ", rest)
        if len(parts) < 3:
            yield found[1], rest, None
            continue
        new = re.sub(r"^\**Suggested EN:?\**:?\s*", "", parts[-1].strip())
        for a, b in ("**", "``", '""', "“”") * 2:
            if len(new) > 1 and new[0] == a and new[-1] == b and a not in new[1:-1].strip("*"):
                new = new[1:-1]
        yield found[1], " - ".join(parts[:-1]), new.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reports", nargs="+")
    ap.add_argument("--level", default="critical,important")
    ap.add_argument("--over")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.over:
        rows = {name: new for path in a.reports for name, _, new in findings(path, a.level.split(",")) if name and new}
        for line in Path(a.over).read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                name, new = line.split("\t", 1)
                rows[name] = new
        rows = [f"{name}\t{new}\n" for name, new in rows.items() if new != "-"]
        Path(a.out).write_text("".join(rows), encoding="utf-8", newline="\n")
        print(len(rows), "lines to change")
        return
    now, lines, odd, n = english(), [], [], 0
    for path in a.reports:
        for name, reason, new in findings(path, a.level.split(",")):
            if new is None or name not in now:
                odd.append(f"#? {Path(path).stem} {name or ''} {reason}{' => ' + new if new else ''}")
                continue
            lines += [f"# {reason}", f"#= {now[name]}", f"{name}\t{new}"]
            n += 1
    Path(a.out).write_text("\n".join(lines + odd) + "\n", encoding="utf-8", newline="\n")
    print(n, "findings,", len(odd), "to read by hand")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
