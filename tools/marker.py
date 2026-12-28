"""Build, tour and check an instrumented PSP disc. Run from the repository root."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

import check_rom
import edited_disc
import insert
import latin
import widths
from widths import RESOURCE
from skill import SCRIPTS

WORK = Path("work/marker")
ROOT = Path("work/extract")
ISO = Path("build/time_travelers_marker.iso")
CONTROL = re.compile(r'<[^>]*>|\\n|\n|%[-.\d]*[sd]|\$')
CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# The messages TT Phone passes to dialog:init (zan_flows.lua, zan_flowb.lua): its full-width two-row window.
PHONE_DIALOG = {f"zan_define.lua:{at}" for at in ("000c05", "000c4f", "001ec5", "001f59", "00273b", "003027")}


def tag(i):
    return CHARS[i // 1296] + CHARS[i // 36 % 36] + CHARS[i % 36]


def group(e):
    """The box a row is drawn in: the one resolver for the marker build, the lint and the insertion."""
    if e["status"] == "data":
        return None
    if e["id"] in PHONE_DIALOG:
        return "phone_dialog"
    jp = e["jp"]
    if e["box"] == "menu":
        if re.fullmatch("[０-９－ ]+|－－:－－|．%s", jp):
            return None
        if e["notes"] == "title =" and jp.endswith("ＥＮＤＬＥＳＳ"):
            return None
        if e["id"].startswith("menu_outline."):
            return "outline_hour" if "story" in e["notes"] else "outline_chapter"
        if e["id"].startswith("menu_guide3."):
            return "help_title" if "title" in e["notes"] else "help_page"
        if e["id"].startswith("menu_tipslist2."):
            return "tip_filter"
        if jp in ("はい", "いいえ"):
            return "dialog_option"
    if e["box"] == "help" and e["id"].startswith("Help_List"):
        return "help_list"
    if e["box"] == "tip" and RESOURCE.match(jp):
        return "tip_media"
    if e["box"] == "chart" and "BadEnd" in e["notes"]:
        return "stop_list"
    if e["id"].startswith(("TUTO029", "TUTO030")):
        return "tutorial_notice"  # menu_tutorial.lua draws these two in a notice window, without the portrait
    if e["box"] == "event" and jp.startswith("＊"):
        return "narration"
    return e["box"]


def marker(e, i, trim=0):
    jp = e["jp"]
    label = "[" + tag(i) + "]"
    kind = group(e)
    if kind in ("chart", "ending", "stop_list") and jp.startswith("Ｎｏ．"):
        return jp.split("　")[0] + "　" + label + " The quick brown fox"
    if kind in ("outline_chapter", "outline_hour", "tip_category", "help_page") or jp in ("はい", "いいえ"):
        return tag(i) if e["max"] and e["max"] < 5 else label
    if e["id"] in TORTURE:
        start, end = TORTURE[e["id"]]
        chars = "".join(map(chr, range(32, 127)))
        return "＊＊" + label + "  " + chars[start:end].translate(LITERAL) + "      "
    letters = {"event": 36, "narration": 44, "choice": 26, "hint": 38, "phone_call": 30,
               "phone_response": 18, "phone_mail": 26, "phone_diary": 26, "phone_tips": 26,
               "help": 30, "help_list": 32, "tip": 40, "tip_media": 18, "tutorial": 30, "tutorial_notice": 40, "outline": 32, "chart": 14,
               "tip_title": 17, "qte": 12, "staffroll": 16}.get(kind, 10)
    resource = RESOURCE.match(jp)
    prefix = resource[0] if resource else ""
    suffix = ""
    if kind == "event" and "「" in jp:
        prefix, suffix = "Alice「", "」"
    if kind == "narration":
        prefix = re.match("＊+", jp)[0]
    tokens = CONTROL.findall(jp)
    letters = max(len(label), letters - trim)
    if e["max"]:
        letters = min(letters, e["max"] - sum(map(len, tokens)))
    if letters < len(label):
        label = tag(i)
    body = (label + " The quick brown fox jumps over the lazy dog 0123456789")[:letters]
    for code in tokens:
        body += code
        if code.startswith("<TIP"):
            body += "TIP"
        elif code in ("\n", r"\n", "$"):
            body += label
    if e["max"] and len(body.encode("cp932")) > e["max"]:
        body = label + "".join(tokens)
    pad = "    " if kind in ("event", "narration") else ""
    if kind == "tip_media":
        # The PSP image covers the left side of the first three rows.
        body = r"\n".join([" " * 46 + label + " Quick fox"] * 3 + [label + " The quick brown fox"])
    return prefix + body + pad + suffix


TORTURE = {"P02A_0000:1": (0, 25), "P02A_0000:2": (25, 48),
           "P02A_0000:3": (48, 71), "P02A_0000:5": (71, 95)}
LITERAL = str.maketrans("<>", "＜＞")


def unused(e):
    # Keep original references in the rebuilt pools. The PSP constructs diary headers
    # from the simulated calendar. The two empty lines and developer slates are cues.
    return (e["box"] == "phone_diary_title" or
            e["box"] == "event" and (not e["jp"].strip() or e["jp"].endswith("のイベントシーンです。")))


def export():
    WORK.mkdir(parents=True, exist_ok=True)
    fonts = latin.fonts(ROOT)
    normal = widths.advances(fonts["umd/psp/fnt/nrm_main.xf"])
    phone_font = widths.advances(fonts["mem/psp/fnt/ttp_main.xf"])
    limits = widths.budgets()
    lines, index, changes = [], [], {}
    number = 0
    for path in sorted(Path("script").rglob("*.json")):
        bank = json.loads(path.read_bytes())
        rows = []
        for e in bank["entries"]:
            kind = group(e)
            if not kind:
                continue
            i = number
            number += 1
            if unused(e):
                rows.append((e, e["jp"].encode("cp932")))
                continue
            font = phone_font if kind.startswith("phone_") else normal
            for trim in range(50):
                text = marker(e, i, trim)
                shown = widths.drawn(text, kind)
                if max(widths.pixels(line, font) for line in shown.split("\n")) <= limits[kind]:
                    break
            else:
                raise ValueError(f"{e['id']}: control codes alone exceed the width")
            rows.append((e, text.encode("utf8" if e["form"] == "utf8" else "cp932")))
            index.append((tag(i), e["id"], kind, text))
            lines.append((e["id"], kind, widths.drawn(e["jp"], kind), widths.drawn(text, kind)))
        if rows:
            for name in [bank["source"], *bank["copies"]]:
                changes[name] = insert.rewrite(name, (ROOT / name).read_bytes(), rows)
    for name, data in [("index", index), ("text", lines)]:
        (WORK / (name + ".tsv")).write_text("".join(
            "\t".join(x.replace("\n", r"\n").replace("\t", " ") for x in row) + "\n" for row in data),
            encoding="utf8")
    print(f"{len(lines)} markers in {len(changes)} files including copies", flush=True)
    # Marker-only access to the phone's built-in sample data, never part of a translation.
    phone = "sep/TTP/psp/script/lua/phone/"
    for file, probes in [("zan_base.lua", [(b"this.dbg" + k + b"=0;", b"this.dbg" + k + b"=1;")
                                           for k in (b"Mail", b"Diary", b"Tips")]),
                         ("zan_flowb.lua", [(b"if(_TTP_DEBUG_SELECT~=false)then", b"if(true)then")])]:
        name = phone + file
        data = changes.get(name, (ROOT / name).read_bytes())
        for before, after in probes:
            assert data.count(before) == 1
            left, _, right = data.partition(before)
            data = left + after + right
        changes[name] = data
    name = phone + "zan_flows.lua"
    assert changes[name].count(b"this.isDebug=0;") == 3
    changes[name] = re.sub(rb"this\.isDebug=0;", b"this.isDebug=1;", changes[name])
    # Phone home > third icon on the top row goes to the PSP phone credit roll.
    begin = changes[name].index(b"this.staffRoll:open();")
    end = changes[name].index(b"this.lipSyncIndex=0;", begin)
    changes[name] = (changes[name][:begin] + re.sub(rb"this\.flowNo=0;\s*this\.isDebug=false;",
                     b"this.flowNo=2;this.isDebug=true;", changes[name][begin:end]) + changes[name][end:])
    name = phone + "zan_flowb.lua"
    changes[name], count = re.subn(rb"(elseif\(this.select==2\)then\s*)this:setNextFlow\(cFlowAlbm\);",
                                   rb"\1this:setNextFlow(cFlowAR);", changes[name], count=1)
    assert count == 1
    name = phone + "zan_base.lua"
    changes[name] = re.sub(rb"this\.textShow=false;", b"this.textShow=true;", changes[name])
    changes.update(fonts)
    widths.verify(lines, fonts, WORK)
    name = "mem/psp/script/lua/menu/menu_timestoplist.lua"
    # Populate the list from the flow table even before the first bad ending.
    changes[name] = re.sub(rb"count = flag:GetCountVal\(str\);", b"count = 1;", changes[name])
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["export", "build", "check"])
    args = parser.parse_args()
    check_rom.check()
    changes = export()
    if args.action == "export":
        return
    edited_disc.build(ROOT, WORK, changes, ISO)
    if args.action == "check":
        from debug import measure
        subprocess.run([sys.executable, "-X", "utf8", "tools/smoke.py", ISO], check=True)
        measure.tour()
        subprocess.run([sys.executable, "-X", "utf8", Path(SCRIPTS) / "boxes.py",
                        WORK / "text.tsv", "docs/boxes.tsv"], check=True)


if __name__ == "__main__":
    main()
