"""English line breaks. The script keeps each entry as flowing text; the rows are made here, from the PSP font widths.

`python -X utf8 tools/layout.py advances` rewrites tools/advances.json from the extended fonts (needs unpack.py output),
so the text checks run in a clone without the game."""
import functools
import json
from pathlib import Path
import re
import sys

import widths

ADVANCES = Path(__file__).with_name("advances.json")
CODE = re.compile(r"<[^>\n]*>")
BLANK = re.compile(r"<BLANK(\d+)>")
EXTRA = "☆★♪♭♯○△□×→◎●◇◆■♂♀∀ωφψΩΘΛμν①②＜＞　"

# Rows per page where the box is fixed. Groups that scroll or open another page have no entry.
ROWS = {"event": 3, "narration": 2, "choice": 1, "chart": 1, "stop_list": 1, "ending": 1, "hint": 3, "navigation": 3,
        "qte": 1, "menu": 4, "dialog_option": 1, "system": 4, "chapter": 1, "character": 1, "outline_chapter": 1,
        "outline_hour": 1, "help_list": 1, "help_title": 1, "help_page": 1, "help": 5, "tutorial": 4, "tip_filter": 1,
        "tip_title": 1, "tip_category": 1, "staffroll": 1, "phone_call": 3, "phone_response": 1, "phone_ui": 2,
        "phone_mail_title": 1, "phone_mail_reply": 1, "phone_tips_title": 2, "phone_credits": 1, "phone_dialog": 2}
# Boxes our build makes wider than the game's (docs/boxes.tsv measures the original):
# outline_chapter: menu_outline.lua gives every label its own x, so a longer one starts further left (its longest starts at 180).
# tip_category: gfx/listmenus.tsv moves the opening bracket, menu_tip.lua's centre moves with it. staffroll: 480 px screen, centred.
# phone_dialog: the phone's full-width message window. The other phone_ui rows sit in narrow headers.
WIDER = {"outline_chapter": 200, "tip_category": 65, "staffroll": 460, "phone_dialog": 330}
# The build (menu_staffroll.lua) scales a staff-roll row wider than 460 px down to 460, at most to STAFF_MIN of its size.
STAFF_MIN = 0.8
PAGE = {"phone_mail": 5, "phone_diary": 5, "phone_tips": 5}  # more rows go to another page
CENTRED = {"event", "hint", "navigation", "system", "menu", "phone_call"}  # rows of even length read better
INSET, INSET_ROWS, INSET_WIDTH = " " * 46, 3, 170  # a TIPS picture covers the left of the first three rows


def tidy(text):
    """A break as the script may write it (backslash n) becomes a real one."""
    return text.replace("\\n", "\n")


@functools.cache
def tables():
    return json.loads(ADVANCES.read_text(encoding="utf-8"))


@functools.cache
def limits():
    return widths.budgets() | WIDER


def face(group):
    return tables()["staff" if group == "staffroll" else "phone" if group.startswith("phone_") else "normal"]


def pixels(line, group):
    font = face(group)
    space = font[" "]
    icons = sum((int(n) + 3) // 4 for n in BLANK.findall(line))
    # A character outside the font is reported by the encoding check. Count it as a full cell here.
    return icons * space + sum(font.get(c, 17) for c in CODE.sub("", line))


def fill(words, group, limit):
    """Greedy rows. limit(row number) gives each row's width."""
    rows = [""]
    for word in words:
        joined = f"{rows[-1]} {word}" if rows[-1] else word
        if rows[-1] and pixels(joined, group) > limit(len(rows) - 1):
            rows.append(word)
        else:
            rows[-1] = joined
    return rows


def units(paragraph):
    """Words, with an icon code and the space it needs kept together."""
    return [w.replace("\0", " ") for w in CODE.sub(lambda m: m[0].replace(" ", "\0"), paragraph).split(" ") if w]


def room(group, i=0):
    """Pixels row i may use. Narration keeps space for the cursor after the last row only."""
    if group == "tip_media" and i < INSET_ROWS:
        return INSET_WIDTH
    if group == "narration" and i == 0:
        return 416
    if group == "staffroll":
        return int(limits()[group] / STAFF_MIN)
    return limits().get(group, 368)


def rows(group, text):
    """The rows the player sees, breaks included."""
    top = room(group, 9)
    out = []
    for paragraph in tidy(text).split("\n"):
        words, done = units(paragraph), len(out)
        made = fill(words, group, lambda i: room(group, done + i))
        if group == "tip_media":
            out += made
            continue
        if len(made) > 1 and (group in CENTRED or len(CODE.sub("", made[-1])) < 8):
            for narrow in range(top // 3, top, 4):  # the narrowest block with as many rows: no orphaned last word
                even = fill(words, group, lambda i: narrow)
                if len(even) == len(made) and max(pixels(r, group) for r in even) <= top:
                    made = even
                    break
        out += made
    return out


def problems(group, text):
    made = rows(group, text)
    bad = []
    if group in ROWS and len(made) > ROWS[group]:
        bad.append(f"{len(made)} rows, the box holds {ROWS[group]} (about {capacity(group)} characters)")
    for i, row in enumerate(made):
        if (n := pixels(row, group)) > room(group, i):
            bad.append(f"row {i + 1} is {n} px, the limit is {room(group, i)}: {row!r}")
    return bad


def capacity(group):
    """A soft character target: what usually fits once words wrap."""
    count = ROWS.get(group, PAGE.get(group, 1))
    return int(sum(room(group, i) for i in range(count)) / 8.4 * (0.93 if count > 1 else 1))


def advances():
    import latin
    fonts = latin.fonts(Path(__file__).resolve().parents[1] / "work/extract")
    out = {}
    for name, path in (("normal", "umd/psp/fnt/nrm_main.xf"), ("phone", "mem/psp/fnt/ttp_main.xf"),
                       ("staff", "mem/psp/fnt/staffroll.xf")):
        font = widths.advances(fonts[path])
        out[name] = {c: font[c] for c in [*map(chr, range(32, 127)), *EXTRA] if c in font}
        print(name, len(out[name]), "missing", [c for c in EXTRA if c not in font])
    ADVANCES.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1:] != ["advances"]:
        sys.exit(__doc__)
    advances()
