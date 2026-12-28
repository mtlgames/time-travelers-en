"""Non-pool text on disc 1.04. No heuristics for writing back into code."""
import re

from text_pools import Span

# ELF file positions, including unaligned arrays and strings following nonzero data.
ELF = {
    "system": (
        0x2BFE3C, 0x2C1EEC, 0x2C1F70, 0x2C1FA4, 0x2C23F4, 0x2C241C, 0x2C24A8, 0x2C2618,
        0x2C27A4, 0x2C2928, 0x2C2A38, 0x2C2A90, 0x2C2AD4, 0x2C2B18, 0x2C2B64, 0x2C2B90,
        0x2C2BBC, 0x2C2F08, 0x2C3B00, 0x2C3B08, 0x2C3C78, 0x2C47F8, 0x2C4840, 0x2C4860,
        0x2C48D4, 0x2C495C, 0x2C49F0, 0x2C4A64, 0x2C53CC, 0x2C545C, 0x2CAE60, 0x2CAE74,
        0x2CAE7C, 0x2CBB44, 0x2CBE5C, 0x2CBE88, 0x2CBEB4, 0x2CBEF8, 0x2CBF34, 0x2CBF58,
        0x2CBF94, 0x2CBFC0, 0x2CC000, 0x2CD300,
    ),
    "chapter": (*range(0x2C3FCD, 0x2C408D, 32), 0x2CB8D0, 0x2CB8E7, 0x2CB8FB, 0x2CB90D,
                0x2CB926, 0x2CB945),
    "character": (0x2CAC6C, 0x2CAC94, 0x2CACB8, 0x2CACE0, 0x2CAD0C, 0x2CAD34),
    "navigation": (0x2CC0EC, 0x2CC978, 0x2CCA1C),
    "tip_category": (0x2CE590, 0x2CE5A0, 0x2CE5B0, 0x2CE5C4, 0x2CE5D8, 0x2CE5E0,
                     0x2CE750, 0x2CE760, 0x2CE770, 0x2CE784, 0x2CE798, 0x2CE7A0,
                     0x2CE890, 0x2CE898),
    "diagnostic": (0x2CAA5C, 0x2CAA8C, 0x2CAABC),
    "format": (0x2C2EFC, *range(0x2C3218, 0x2C3230, 4), 0x2C41E8, 0x2C41EC, 0x2CB5E1,
               0x2CB9C8, 0x2CB9D0, 0x2CB9D4),
}


def executable(b):
    assert b.startswith(b"\x7fELF")
    for box, offsets in ELF.items():
        for at in offsets:
            n = b.index(0, at) - at
            assert n and not b[at:at + n].isascii()
            # Seven PSP utility errors use UTF-8 even though adjacent prompts are Shift-JIS.
            form = "utf8" if 0x2C2A38 <= at <= 0x2C2BBC else "nul"
            yield Span(at, n, box, limit=n, form=form, data=box in ("diagnostic", "format"))


TOKEN = re.compile(
    r"(?P<comment>--\[\[.*?\]\]|--[^\r\n]*)"
    r"""|(?P<quote>["'])(?P<literal>(?:\\.|(?!(?P=quote))[^\r\n\\])*)(?P=quote)"""
    r"|string\.char\((?P<args>0x[\da-fA-F]{2}(?:,0x[\da-fA-F]{2})*)\)", re.S)
DEBUG = re.compile(r"\bprint\s*\(|:\w*Set\w*Motion\s*\(", re.I)


def char_bytes(args):
    return bytes(int(x, 16) for x in args.split(b","))


def char_args(raw):
    return b",".join(b"0x%02x" % x for x in raw)


def lua(b, path):
    # Lex Unicode, not bytes: Shift-JIS trail byte 5C isn't a Lua backslash.
    source = b.decode("cp932")
    assert source.encode("cp932") == b
    cursor = offset = 0
    for match in TOKEN.finditer(source):
        gap = source[cursor:match.start()]
        if not gap.isascii() or re.search(r"string\.char\(\s*0x[89a-fA-F]", gap):
            raise ValueError(f"{path}: unparsed Lua near {gap[-90:]!r}")
        offset += len(gap)
        cursor = match.end()
        begin = offset
        offset += len(match[0].encode("cp932"))
        if match["comment"]:
            continue
        args = match["args"] is not None
        literal = match["args" if args else "literal"]
        raw = literal.encode("cp932")
        if args:
            raw = char_bytes(raw)
        if raw.isascii():
            continue
        line = source[source.rfind("\n", 0, match.start()) + 1:match.start()].strip()
        box = "qte" if path.suffix == ".qte" else "phone_ui" if path.stem.startswith("zan_") else "menu"
        reason = ""
        if DEBUG.search(line) or path.stem in {"zan_flowb", "menu_sample"}:
            reason = "debug or motion identifier"
        elif re.search(r"(?:==|~=)\s*$", line):
            reason = "save comparison key"
        elif "m_result =" in line:
            reason = "QTE result label"
        elif line.startswith(("cEnEm=", "global.Split(")):
            reason = "digit conversion or delimiter"
        elif line.startswith("cStaffRoll="):
            box = "phone_credits"
        prefix = begin + match.start("args" if args else "literal") - match.start()
        note = reason or line.split("(")[0].split("{")[0][:64]
        yield Span(prefix, len(literal.encode("cp932")), box, note=note, data=bool(reason),
                   form="char" if args else "literal")
    assert source[cursor:].isascii() and "string.char(0x8" not in source[cursor:]
