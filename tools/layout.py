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

# Rows per page where the box is fixed. Groups that open another page have no entry (PAGE); nothing in the game scrolls.
ROWS = {"event": 3, "narration": 2, "choice": 1, "chart": 1, "stop_list": 1, "ending": 1, "hint": 3, "navigation": 3,
        "qte": 1, "menu": 4, "dialog_option": 1, "system": 4, "chapter": 1, "character": 1, "outline_chapter": 1,
        "outline_hour": 1, "outline": 10, "tip": 10, "tip_media": 10, "help_list": 1, "help_title": 1, "help_page": 1, "help": 5, "tutorial": 4,
        "tutorial_notice": 3, "tip_filter": 1,
        "tip_title": 1, "tip_category": 1, "staffroll": 1, "phone_call": 3, "phone_response": 1, "phone_ui": 2,
        "phone_mail_title": 1, "phone_mail_reply": 1, "phone_tips_title": 2, "phone_credits": 1, "phone_dialog": 2}
# Boxes our build makes wider than the game's (docs/boxes.tsv measures the original):
# outline_chapter: menu_outline.lua gives every label its own x, so a longer one starts further left (its longest starts at 180).
# tip_category: gfx/listmenus.tsv moves the opening bracket, menu_tip.lua's centre moves with it. staffroll: 480 px screen, centred.
# outline, tip, tip_media: patches.recap and patches.tips.
WIDER = {"outline_chapter": 200, "tip_category": 65, "staffroll": 460, "outline": 372, "tip": 392, "tip_media": 392}
VARIABLE = re.compile(r"%[sd]")
GLYPH = re.compile(r"<[^>\n]*>|.")  # a control code stays whole when a symbol run is split
WORD = re.compile("[A-Za-z0-9]")
SLOT = 0xE000  # a variable while its row is being broken: one private-use character per field
# The build (menu_staffroll.lua) scales a staff-roll row wider than 460 px down to 460, at most to STAFF_MIN of its size.
STAFF_MIN = 0.8
PAGE = {"phone_mail": 5, "phone_diary": 5, "phone_tips": 5}  # more rows go to another page
CENTRED = {"event", "hint", "navigation", "tutorial_notice", "system", "menu", "phone_call"}  # rows of even length read better
PICTURES = Path(__file__).with_name("tip_pictures.tsv")
TIP_X, TIP_Y, TIP_STEP = 62, 37, 22  # where the first row of a TIPS entry starts, and the distance to the next (patches.tips)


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


def pixels(line, group, reserve=()):
    """reserve: the pixels of each variable's widest value, for the characters mark() put in their place."""
    font = face(group)
    space = font[" "]
    icons = sum((int(n) + 3) // 4 for n in BLANK.findall(line))
    # A character outside the font is reported by the encoding check. Count it as a full cell here.
    return icons * space + sum(reserve[ord(c) - SLOT] if 0 <= ord(c) - SLOT < len(reserve) else font.get(c, 17)
                               for c in CODE.sub("", line))


def mark(text, reserve):
    """(text with one SLOT character per variable, the variables) when widths are reserved for them."""
    found = VARIABLE.findall(text) if reserve else []
    if len(found) > len(reserve):
        raise ValueError(f"{len(found)} variables, {len(reserve)} reserved widths: {text!r}")
    number = iter(range(len(found)))
    return VARIABLE.sub(lambda m: chr(SLOT + next(number)), text) if found else text, found


def unmark(row, found):
    for i, variable in enumerate(found):
        row = row.replace(chr(SLOT + i), variable)
    return row


def fill(words, group, limit, reserve=()):
    """Greedy rows. limit(row number) gives each row's width."""
    rows = [""]
    for word in words:
        joined = f"{rows[-1]} {word}" if rows[-1] else word
        if rows[-1] and pixels(joined, group, reserve) > limit(len(rows) - 1):
            rows.append(word)
        else:
            rows[-1] = joined
        # A run of symbols has no words to keep whole (Mezaki's gibberish): it breaks between any two glyphs.
        while pixels(rows[-1], group, reserve) > limit(len(rows) - 1) and symbols(rows[-1]):
            glyphs = GLYPH.findall(rows[-1])
            fits = 1
            while fits < len(glyphs) and pixels("".join(glyphs[:fits + 1]), group, reserve) <= limit(len(rows) - 1):
                fits += 1
            if fits == len(glyphs):
                break
            rows[-1:] = ["".join(glyphs[:fits]), "".join(glyphs[fits:])]
    return rows


def symbols(row):
    """One unit without a letter or digit; control codes aside."""
    said = CODE.sub("", row)
    return " " not in said and not WORD.search(said)


def units(paragraph):
    """Words, with an icon code and the space it needs kept together."""
    return [w.replace("\0", " ") for w in CODE.sub(lambda m: m[0].replace(" ", "\0"), paragraph).split(" ") if w]


@functools.cache
def pictures():
    rows = [line.split("\t") for line in PICTURES.read_text(encoding="utf-8").splitlines() if line[0] != "#"]
    return {name: (int(right), int(bottom)) for name, right, bottom in rows[1:]}


def inset(key):
    """(rows beside the picture of a TIPS entry, the spaces that push them clear of it), or None without a picture."""
    if (name := key.split("_")[0]) not in pictures():
        return None
    right, bottom = pictures()[name]
    return -((TIP_Y - bottom - 1) // TIP_STEP), -((TIP_X - right - 14) // int(face("tip")[" "]))


def room(group, i=0, beside=None):
    """Pixels row i may use. Narration keeps space for the cursor after the last row only. beside: see inset()."""
    if beside and i < beside[0]:
        return limits()[group] - beside[1] * face(group)[" "]
    if group == "narration" and i == 0:
        return 416
    if group == "tutorial" and i == 3:
        return 220  # the Cancel button starts 239 px in, and the cursor follows the last row
    if group == "staffroll":
        return int(limits()[group] / STAFF_MIN)
    return limits().get(group, 368)


def rows(group, text, reserve=(), one_line=None, beside=None):
    """The rows the player sees, breaks included. reserve: see pixels(); one_line: the game never breaks this one;
    beside: see inset()."""
    if one_line:
        return tidy(text).split("\n")
    text, found = mark(text, reserve)
    top = room(group, 9)
    out = []
    for paragraph in tidy(text).split("\n"):
        words, done = units(paragraph), len(out)
        made = fill(words, group, lambda i: room(group, done + i, beside), reserve)
        if beside:
            for less in range(4, 80, 4):  # no orphaned last word: every row a little shorter
                if len(made) == 1 or len(CODE.sub("", made[-1])) >= 8:
                    break
                even = fill(words, group, lambda i: room(group, done + i, beside) - less, reserve)
                if len(even) == len(made):
                    made = even
            out += made
            continue
        if len(made) > 1 and (group in CENTRED or len(CODE.sub("", made[-1])) < 8):
            for narrow in range(top // 3, top, 4):  # the narrowest block with as many rows: no orphaned last word
                even = fill(words, group, lambda i: narrow, reserve)
                if len(even) == len(made) and all(pixels(r, group, reserve) <= min(top, room(group, done + i, beside))
                                                  for i, r in enumerate(even)):
                    made = even
                    break
        out += made
    return [unmark(row, found) for row in out]


def problems(group, text, reserve=(), one_line=None, beside=None):
    """What does not fit, with every variable at its widest value."""
    if (n := len(VARIABLE.findall(text))) != len(reserve):
        return [f"{n} variables, {len(reserve)} reserved widths: add the row to tools/reserve.py"]
    made = rows(group, text, reserve, one_line, beside)
    bad = []
    most = 1 if one_line else ROWS.get(group)
    if most and len(made) > most:
        bad.append(f"{len(made)} rows, the box holds {most} (about {capacity(group)} characters)")
    for i, row in enumerate(made):
        limit = one_line or room(group, i, beside)
        if (n := pixels(mark(row, reserve)[0], group, reserve)) > limit:
            bad.append(f"row {i + 1} is {n} px, the limit is {limit}: {row!r}")
    return bad


def capacity(group):
    """A soft character target: what usually fits once words wrap."""
    count = ROWS.get(group, PAGE.get(group, 1))
    return int(sum(room(group, i) for i in range(count)) / 8.4 * (0.93 if count > 1 else 1))


def measure(fonts):
    """{face: {character: pixels}} of the fonts {path: bytes} the English disc carries."""
    out = {}
    for name, path in (("normal", "umd/psp/fnt/nrm_main.xf"), ("phone", "mem/psp/fnt/ttp_main.xf"),
                       ("staff", "mem/psp/fnt/staffroll.xf")):
        font = widths.advances(fonts[path])
        out[name] = {c: font[c] for c in [*map(chr, range(32, 127)), *EXTRA] if c in font}
    return out


def advances():
    import latin
    out = measure(latin.fonts(Path(__file__).resolve().parents[1] / "work/extract"))
    for name, font in out.items():
        print(name, len(font), "missing", [c for c in EXTRA if c not in font])
    ADVANCES.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1:] != ["advances"]:
        sys.exit(__doc__)
    advances()
