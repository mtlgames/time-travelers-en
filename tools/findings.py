"""The review reports as one list to judge: what each finding wants, beside the English as it stands.

    python -X utf8 tools/findings.py REPORT.md ... [--level critical,important|minor] --out FILE

FILE gets, for each finding, `id<TAB>suggested English` below comment lines with the reason and the current English.
Delete or reword what you don't agree with, then `batches.py fix FILE --since none`. Lines that don't parse are listed at the end
as `#?` and need reading.
"""
import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
ID = re.compile(r"^(?:[-*]\s+)?(?:\[\s?\]\s*)?`?((?:[A-Za-z0-9_./]+?)(?:\.[a-z]+)*:[0-9A-Za-z_]+)`?\s*(?:[-–—:|]|$)")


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
        new = parts[-1].strip()
        if len(new) > 1 and new[0] == new[-1] and new[0] in "`":
            new = new[1:-1]
        elif len(new) > 1 and new[0] == "“" and new[-1] == "”" and "“" not in new[1:]:
            new = new[1:-1]
        yield found[1], " - ".join(parts[:-1]), new.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("reports", nargs="+")
    ap.add_argument("--level", default="critical,important")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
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
