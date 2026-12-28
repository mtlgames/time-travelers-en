"""PSP FNTP01 advances and player-visible strings for the width gate."""
from pathlib import Path
import re

from latin import tables
from level5 import xpck

BOXES = Path("docs/boxes.tsv")
RESOURCE = re.compile(r":(?:texture|movie|model)=[^:]+:pos=\d+,\d+:")
RUBY = re.compile(r"\[([^\[\]/]+)/[^\[\]]+\]")
TAG = re.compile(r"<[^>]+>")


def budgets():
    limits = {}
    for row in BOXES.read_text(encoding="utf8").splitlines():
        if not row or row.startswith("#"):
            continue
        group, wrap, width, shot, note = row.split("\t")
        if wrap != "px" or group in limits or not note:
            raise ValueError(row)
        limits[group] = int(width)
    return limits


def drawn(text, group):
    """Reduce control markup for the width view. The underlying source stays untouched."""
    text = RESOURCE.sub("", text).replace(r"\n", "\n")
    if group == "event" and "「" in text:
        text = text.split("「", 1)[1].removesuffix("」")
    elif group == "narration":
        text = text.lstrip("＊")
    elif group == "stop_list":
        text = text.partition("　")[2]
    elif group == "phone_tips_title":
        text = text.replace("$", "\n")
    text = text.replace("%d", "12").replace("%s", "2026")
    text = RUBY.sub(r"\1", text)
    text = re.sub(r"<BLANK(\d+)>", lambda m: " " * ((int(m[1]) + 3) // 4), text)
    return TAG.sub("", text)


def advances(font):
    # One extra pixel between characters in the normal message renderer.
    _, main, _ = tables(dict(xpck(font))["FNT.bin"])
    return {chr(c): 1 + (record[0] >> 10) for c, record in main.items()}


def pixels(line, widths):
    return sum(widths[c] for c in line)


def verify(records, fonts, work):
    limits = budgets()
    normal = advances(fonts["umd/psp/fnt/nrm_main.xf"])
    phone = advances(fonts["mem/psp/fnt/ttp_main.xf"])
    staff = advances(fonts["mem/psp/fnt/staffroll.xf"])
    failures, seen = [], set()
    for name, group, jp, en in records:
        seen.add(group)
        font = staff if group == "staffroll" else phone if group.startswith("phone_") else normal
        for line in en.split("\n"):
            n = pixels(line, font)
            if n > limits[group]:
                failures.append((group, name, n, limits[group], line))
    if failures:
        first = {row[0]: row[1:] for row in failures}
        raise ValueError(f"{len(failures)} over budget: {first}")
    if seen != set(limits):
        raise ValueError(f"unused measurements: {set(limits)-seen}")
    (work / "widths.tsv").write_text(
        "".join(f"{chr(c)}\t{normal[chr(c)]}\n" for c in range(32, 127)), encoding="utf8")
    print(f"pixel check: {len(records)} markers across {len(seen)} groups")
