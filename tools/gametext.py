"""Between a bank row (raw game string) and what a translator sees: view() on the way out, compose() on the way back."""
import functools
import json
from pathlib import Path
import re

import layout
import marker
import reserve
from widths import RESOURCE

RUBY = re.compile(r"\[([^\[\]/]+)/([^\[\]]+)\]")
SPEAKERS = Path(__file__).with_name("speakers.json")  # Japanese speaker label: English
SPEECH = re.compile(r"([^「]{1,40})「([\s\S]*)」\s*")
NUMBERED = re.compile("(Ｎｏ．[０-９]+(?:－[０-９]+)?)[　 ]")
WIDE = {i + 0xFEE0: i for i in [*range(48, 58), *range(65, 91), *range(97, 123)]}
NARROW = {i + 0xFEE0: i for i in range(33, 127)} | {0x3000: " ", ord("…"): "...", ord("。"): ".", ord("、"): ",",
                                                   ord("～"): "~", ord("－"): "-"}
KATAKANA = re.compile("[ァ-ヺ]")
# Typing slips in two original codes. The rebuilt strings use the form the engine reads everywhere else.
CODE_FIXES = {"<W10]>": "<W10>", "<wv60>": "<WV60>"}


def reading(m):
    """Ruby is dropped unless the reading says something else than the word (現実 read as リアル)."""
    base, ruby = m[1], m[2]
    said = KATAKANA.search(ruby) and re.search("[一-鿿]", base) and not re.search("[Ａ-Ｚａ-ｚA-Za-z]", base)
    return f"{base}({ruby})" if said else base


def join(m):
    """A stored line break is only layout, unless a sentence or a list row ends there."""
    before, after = m[1], m[2]
    return before + (" / " if before in "。！？…」』】" or after == "・" else "") + after


def view(entry):
    """{speaker, jp, form}: the Japanese without ruby, layout breaks, speaker and record prefixes."""
    text, group = entry["jp"], marker.group(entry)
    for bad, good in CODE_FIXES.items():
        text = text.replace(bad, good)
    text = RESOURCE.sub("", RUBY.sub(reading, text)).replace("\\\\n", "\n").replace("\\n", "\n").strip("\n　 ")
    speaker, form = "", group
    if group == "event" and (m := SPEECH.fullmatch(text)):
        speaker, text = m[1], m[2]
        form = "speech"
    elif group == "narration":
        form = "thought" if not text.startswith("＊＊") else "narration"
        text = text.lstrip("＊")
    elif m := NUMBERED.match(text):
        text = text[m.end():]
    text = text.replace("\n<B>", "<B>")
    text = re.sub(r"([^\s])[　 ]*\n[　 ]*(?=(\S))", lambda m: join(m)[:-1], text)
    return {"speaker": speaker, "jp": re.sub(r"\s*\n\s*", " / ", text).translate(WIDE), "form": form}


@functools.cache
def speakers():
    return json.loads(SPEAKERS.read_text(encoding="utf-8"))


def automatic(jp):
    """English for a row without Japanese words (？？？, ……, TIME LOCK): the same text in ASCII."""
    return jp.translate(NARROW)


def compose(entry, en):
    """The string to insert: rows broken to the box, with the speaker, number or picture code of the original."""
    group, raw = marker.group(entry), entry["jp"]
    if not en:
        en = automatic(view(entry)["jp"])
    options = reserve.options(entry["id"], group)
    text = "\n".join(layout.rows(group, en, **options))
    if group == "tip_media":
        count, spaces = options["beside"]
        made = text.split("\n")
        text = RESOURCE.match(raw)[0] + "\n".join([" " * spaces + row for row in made[:count]] + made[count:])
    elif group == "narration":
        text = re.match("＊+", raw)[0] + text
    elif group == "event" and (m := SPEECH.fullmatch(RUBY.sub(r"\1", raw).replace("\\n", "\n"))):
        text = f"{speakers()[m[1]]}「{text}」"
    elif m := NUMBERED.match(raw):
        text = m[1].translate(NARROW).replace("No.", "No. ") + "　" + text
    text = text.replace("é", "②")  # the game draws é with this code
    file = entry["id"].split(":")[0]
    if file == "EBOOT.ELF" or file.endswith((".bin", ".scn")) and not file.endswith(".cfg.bin"):
        return text  # C strings hold real line breaks
    return text.replace("\n", "\\\\n" if entry["form"] == "char" else "\\n")


def shown(entry):
    """The rows of the composed string that count against the box: what the player sees, without the speaker cue, the
    narration mark, the stop list's number and the picture's indent."""
    group = marker.group(entry)
    text = RESOURCE.sub("", compose(entry, entry["en"])).replace("\\\\n", "\n").replace("\\n", "\n")
    if group == "event" and "「" in text:
        text = text.split("「", 1)[1].removesuffix("」")
    elif group == "narration":
        text = text.lstrip("＊")
    elif group == "stop_list":
        text = text.partition("　")[2]
    elif group == "phone_tips_title":
        text = text.replace("$\n", "$").replace("$", "\n")  # two titles, drawn apart
    rows = text.split("\n")
    if group == "tip_media":
        rows = [r.lstrip(" ") for r in rows]
    return rows


def composed_problems(entry):
    """What does not fit in the string as inserted, automatic text included, with every variable at its widest."""
    group = marker.group(entry)
    options = reserve.options(entry["id"], group)
    rows = shown(entry)
    most = 1 if options["one_line"] else layout.ROWS.get(group)
    bad = [f"composed: {len(rows)} rows, the box holds {most}"] if most and len(rows) > most else []
    marked = layout.mark("\n".join(rows), options["reserve"])[0].split("\n")
    for i, row in enumerate(marked):
        limit = options["one_line"] or layout.room(group, i, options["beside"])
        if (n := layout.pixels(row, group, options["reserve"])) > limit:
            bad.append(f"composed: row {i + 1} is {n} px, the limit is {limit}: {rows[i]!r}")
    return bad
