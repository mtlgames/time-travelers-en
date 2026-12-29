"""Code the English needs: glue between translated pieces, boxes made wider, positions that depend on the text.

Each patch names how many places it must hit, so a wrong or already patched input fails the build."""
import re
import struct
from pathlib import Path

import layout
import logwrap
import reserve

PHONE = "sep/TTP/psp/script/lua/phone/"
MENU = "mem/psp/script/lua/menu/"


def sub(data, pattern, repl, count, name):
    out, n = re.subn(pattern, repl, data)
    if n != count:
        raise ValueError(f"{name}: {pattern!r} hit {n} places, not {count}")
    return out


def phone_status(data):
    """"Mikoto is having lunch at school.": the Japanese puts the place first, English after the activity."""
    name = "zan_define.lua"
    data = sub(data, rb'cTextEventMkt\.\.this\.area\.view\.\."[^"]*"\.\.cEvent\[stat\]\.stat;',
               rb'cTextEventMkt.." "..string.sub(cEvent[stat].stat,1,-2).." "..this.area.view..".";', 2, name)
    return sub(data, rb"cTextEventMkt\.\.cEvent\[stat\]\.stat;", rb'cTextEventMkt.." "..cEvent[stat].stat;', 2, name)


def phone_dates(data):
    """Dates made in code: month/day/year in half-width digits."""
    name = "zan_flows.lua"
    data = sub(data, rb"s2=zanEnToEm\(y\)\.\.[^;]*;", rb's2=mo.."/"..d.."/"..y..".";', 2, name)
    data = sub(data, rb"t2=zanEnToEm\(y\);", rb"t2=y;", 2, name)
    return sub(data, rb"s2=zanEnToEm\(y\);", rb"s2=y;", 2, name)


def tickers(data, names, count, name):
    """The text objects of the one-row tickers hold 63 characters and drop the rest: "Mikoto is competing in the
    Inter-High qualifiers in the Science Club room." has 74."""
    return sub(data, rb"(this\.(?:" + names + rb")=this\.env:Text_Create\([^,]+,)64,",
               rb"\g<1>%d," % reserve.TICKER_ROOM, count, name)


def birthday(data):
    """"I see, I see. %s." gets month/day: the Japanese day suffix would add a second full stop."""
    return sub(data, rb'v2=""\.\.v3\.\.cTextCmnBaseMonth\.\.v4\.\.cTextCmnBaseDay;',
               rb'v2=""..v3..cTextCmnBaseMonth..v4;', 1, "zan_flowb.lua")


def subtitles(data):
    """TT Phone calls: the script asks for 0 px between letters, but the engine keeps that for the first row only; the rows
    that scroll in have its default of 1 px. English needs the 1 px everywhere ("You mean it" ran together)."""
    return sub(data, rb"this\.msg:Msg_SpaceSet\(0,0,0\);", rb"this.msg:Msg_SpaceSet(1,0,0);", 1, "zan_flowb.lua")


def directions(data):
    """The date calls hold 61 notes for the staff ("Fade out (time passes), then fade in"), and the game shows them like
    speech. They are the only texts there without a voice clip: draw spaces, as long as the note, so the timing stays."""
    return sub(data, rb"str=pw\.ward;", b"str=pw.ward;\r\nif(this.type==cCallTypeSpD and pw.voice==nil)then\r\n"
               b'str=string.rep(" ",string.len(str));\r\nend', 1, "zan_flowb.lua")


def phone_subtitles(data):
    """A new TT Phone has its subtitles off; the calls are in Japanese, so they start on (Custom still turns them off)."""
    return sub(data, rb"this\.textShow=false;", rb"this.textShow=true;", 2, "zan_base.lua")


FAREWELL = Path(__file__).resolve().parents[1] / "script/farewell.tsv"


FAREWELL_WIDTH = 430   # px: one row, or two of even length


def farewell_lines():
    """[(clip, seconds, rows of English)] of the last scene, in the order of its clips."""
    out = []
    for line in FAREWELL.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        clip, seconds, _, english = line.split("\t")
        for width in range(min(FAREWELL_WIDTH, max(layout.pixels(english, "phone_call") // 2, 1)), FAREWELL_WIDTH + 1):
            rows = layout.fill(english.split(), "phone_call", lambda i: width)
            if len(rows) <= (1 if layout.pixels(english, "phone_call") <= FAREWELL_WIDTH * 0.7 else 2):
                break
        else:
            raise ValueError(f"farewell.tsv: {clip} does not fit: {rows}")
        out.append((clip, float(seconds), rows))
    return out


def farewell(data):
    """The last scene of the phone is voiced but has no text in the original: subtitles, set when a clip starts. Four
    black copies make the dark edge. The game's own edge (Msg_GradationSet, in the subtitles of a call) draws a picture
    of each string, and this scene has no memory left for it: the edge is missing from line 2 and line 3 hangs."""
    name, said = "zan_flows.lua", farewell_lines()
    if len(said) != 35:
        raise ValueError(f"farewell.tsv: {len(said)} lines for 35 clips")

    def text(rows):
        return '"' + r"\n".join(r.replace("\\", "\\\\").replace('"', '\\"') for r in rows) + '"'
    table = "{" + ",".join(text(rows) for _, _, rows in said) + "}"

    def put(at, new):       # new goes in front of the line(s) at
        nonlocal data
        data = sub(data, re.escape(at), lambda m: new.encode("ascii") + b"\r\n" + m[0], 1, name)
    put(b"this.voiceFrame={184,", f"this.sub=nil;\r\nthis.subNo=nil;\r\nthis.subText={table};")
    put(b"if(this.text==nil)then\r\nthis.text=this.env:Text_Create(this.textName,64,",
        "if(this.sub==nil)then\r\nthis.sub={};\r\nlocal at={{-1,0},{1,0},{0,-1},{0,1},{0,0}};\r\n"
        "for i=1,5 do\r\nlocal prio,light=TT1_2DO_PRIO_WIN_B,0;\r\n"
        "if(i==5)then\r\nprio,light=TT1_2DO_PRIO_WIN_F,1;\r\nend\r\n"
        'local t=this.env:Text_Create(CzanAR.cName.."Sub"..i,112,TT1_RES_FNT_NRM,TT1_LAYER_NOW,TT1_SCREEN_A,prio);\r\n'
        "t:Msg_SpaceSet(1,1,-1);\r\nt:Msg_SetCenterX(true);\r\nt:Color_SetRGB(light,light,light);\r\n"
        "t:Pos_SetVal(200+at[i][1],196+at[i][2]);\r\nt:SetEnableDraw(false);\r\nthis.sub[i]=t;\r\nend\r\nend")
    put(b"if(this.text~=nil)then\r\nthis.env:Text_Destroy(this.textName);",
        'if(this.sub~=nil)then\r\nfor i=1,5 do\r\nthis.env:Text_Destroy(CzanAR.cName.."Sub"..i);\r\nend\r\n'
        "this.sub=nil;\r\nend")
    put(b"ret,ch=this.env:STR_Open(TT1_SND_STR_EVT,name,0,true,this.lipSyncCh);", "this.subNo=this.lipSyncIndex;")
    put(b"if(lxpConfig_GetPlatform()==LXP_PLATFORM_PSP)then\r\nif(this.motF >=7228)then",
        "if(this.subNo~=nil)then\r\nfor i=1,5 do\r\n"
        "this.sub[i]:Msg_SetString(this.env,this.subText[this.subNo]);\r\n"
        "this.sub[i]:SetEnableDraw(vStatus:isTextShow());\r\nend\r\nthis.subNo=nil;\r\nend\r\n"
        "if(this.motF>=7228)then\r\nfor i=1,5 do\r\nthis.sub[i]:SetEnableDraw(false);\r\nend\r\nend")
    return data


def outline(data, names):
    """Route names end where the Japanese ones did (370 px; the script's x is in a 400 px wide space)."""
    calls = re.compile(rb"(text_hen01 = env:Text_CreateSet\(string\.char\([0-9a-fx,]+\), )(\d+)")
    todo = iter(names)

    def place(m):
        return m[1] + str(int((370 - layout.pixels(next(todo), "outline_chapter")) / 1.2)).encode()
    out, n = calls.subn(place, data)
    if n != len(names):
        raise ValueError(f"menu_outline.lua: {n} route names, {len(names)} in the script")
    return out


def close_rows(data, string, count, name):
    """Rows 22 px apart (21 + 1) instead of 33: no room for furigana (-1), so ten rows fit where the Japanese needs six.
    The game lays a string out when it is set, so it is set again with the new spacing."""
    return sub(data, rb"(?m)^([ \t]*)(text_outline01:Color_SetALP\(0\.0\);)",
               rb"\1text_outline01:Msg_SpaceSet(1, 1, -1);\r\n\1text_outline01:Msg_SetString(env, " + string
               + rb");\r\n\1\2", count, name)


def recap(data, names):
    """Story So Far: closer rows, and the text starts 56 px further left (the script's x is in a 400 px wide space)."""
    name = "menu_outline.lua"
    data = sub(data, rb"(Text_CreateSet\(message01,\s+)83, 29", rb"\g<1>36, 29", 1, name)
    return close_rows(outline(data, names), b"message01", 1, name)


def tips(data, name):
    """The category name is centred 5 px left: its opening bracket moved (gfx/listmenus.tsv). Closer and wider rows.
    Two near copies: menu_tip.lua opens an entry from a scene, menu_tipslist4.lua from the TIPS list."""
    data = sub(data, rb"text_category01:Pos_SetVal\(314\.0\);", rb"text_category01:Pos_SetVal(310.0);", 2, name)
    data = sub(data, rb"env:Text_WidthSet\( TT1_SCREEN_A, 372 \);", rb"env:Text_WidthSet( TT1_SCREEN_A, 408 );", 1, name)
    return close_rows(data, b"tiptext", 2, name)


def filters(data, names):
    """The folders of the TIPS List: each name has an x of its own, made for the Japanese. English is centred in the folder
    (130 and 354 on the screen; the script's x is in a 400 px wide space), at one height per row. "？？？" stays."""
    name = "menu_tipslist2.lua"
    if len(names) != 8:
        raise ValueError(f"{name}: {len(names)} folder names, not 8")
    old = [(b"96", 50), (b"280", 50), (b"90", 87), (b"280", 89), (rb"9[47]", 128), (b"280", 128), (b"87", 167), (b"280", 167)]
    for i, (text, (x, y)) in enumerate(zip(names, old)):
        new = (354 if i % 2 else 130) - layout.pixels(text, "tip_filter") / 2
        data = sub(data, rb"(text_koumoku0%d:Pos_(?:Move|Set)Val\()%s\.0, %d\.0" % (i + 1, x, y),
                   rb"\g<1>%.1f, %d.0" % (new / 1.2, (89 if y == 87 else y) - 4), 2, name)  # 4: no furigana above
    return data


def guide(data):
    """The Beginner's Guide box is a fixed picture made for three rows with furigana, 26 px apart. English has up to four:
    20 px apart, without the furigana space, they end above the Cancel button."""
    name = "menu_tutorial.lua"
    data = sub(data, rb"(?m)^(\t\ttxt_obj:Msg_SpaceSet\( 1, )-6, 1 \);", rb"\g<1>-1, -1 );", 1, name)
    return sub(data, rb"txt_obj:Pos_SetVal\( 118, 78 \);", rb"txt_obj:Pos_SetVal( 118, 75 );", 1, name)


def staffroll(data, rows):
    """Rows wider than 460 px are drawn smaller (D16). rows: every English row of the roll."""
    font, limit = layout.face("staffroll"), layout.WIDER["staffroll"]
    wide = {}
    for row in rows:
        n = sum(font.get(c, 17) for c in row)
        if n > limit:
            if n * layout.STAFF_MIN > limit or '"' in row or "\\" in row:
                raise ValueError(f"staff roll: {row!r} cannot be scaled to fit ({n} px)")
            wide[row] = limit / n
    table = "".join(f'["{row}"]={k:.3f},' for row, k in sorted(wide.items()))
    name = "menu_staffroll.lua"
    head = b"local\tline_max = 14;"
    data = sub(data, rb"local[ \t]+line_max[ \t]*=[ \t]*14;",
               head + b"\r\nlocal\tfit={" + table.encode("cp932") + b"};", 1, name)
    k = b"*(fit[str] or 1)"
    for x, y, tail in ((b"0.07*zm", b"0.07*zm", b", 1.0"), (b"0.1*zm", b"0.1*zm", b",  1.0"),
                       (b"0.75", b"0.75", b""), (b"1.0", b"1.0", b"")):
        old = rb"text_line\[i\]:Scl_SetVal\( %s,\s*%s%s \);" % (re.escape(x), re.escape(y), re.escape(tail))
        new = b"text_line[i]:Scl_SetVal( " + x + k + b", " + y + k + tail + b" );"
        data = sub(data, old, new.replace(b"\\", b"\\\\"), 1, name)
    return data


# (RAM address, original word, new word, what it is). No relocation touches these words.
EBOOT_WORDS = [
    # A spoken line without a Japanese end mark gets "。" appended (compare loop at 0x8916928): every line now takes the
    # path of a match. beq $a2, $a0, +30 -> b +30
    (0x891692C, 0x10C4001E, 0x1000001E, "the end-mark compare"),
    # Voiced text types at (bytes of the line) / (length of the voice * 100): two-byte Japanese is complete at about 60%
    # of the voice, one-byte English only at its end. lui $a0, 100.0 -> 37.5 gives English the Japanese pace
    # (P02A_0140:0 filmed on both discs, tools/debug/film.py).
    (0x891F190, 0x3C0442C8, 0x3C044216, "the typing speed of the message window"),
    (0x8890038, 0x3C0442C8, 0x3C044216, "the typing speed of Lua captions"),
    # The Text Log joins the rows of a spoken line but keeps those of narration ("**" in front), which are wider than the
    # log: three copies of the code branch past the call of the join; now they branch to it.
    (0x89148BC, 0x10000010, 0x1000000B, "narration in the log (count)"),
    (0x891D554, 0x10000010, 0x1000000B, "narration in the log (new line)"),
    (0x8926AB0, 0x10000010, 0x1000000B, "narration in the log (list)"),
]


def eboot(data, log=None):
    out = bytearray(data)
    wrap = [(address, old, new, "the Text Log wrap") for address, (old, new) in logwrap.words(data).items()]
    for address, old, new, what in EBOOT_WORDS + wrap:
        at = 0xA0 + address - 0x8804000        # first segment at file offset 0xA0, loaded at 0x8804000
        word, = struct.unpack_from("<I", data, at)
        if word != old:
            raise ValueError(f"EBOOT: {word:#010x} where {what} should be")
        struct.pack_into("<I", out, at, new)
        if log is not None:
            log.append((at, data[at:at + 4], bytes(out[at:at + 4]), "patches.eboot"))
    return bytes(out)


def code(changes, read, english, log=None):
    """Add the patched files to changes. read(path): the file as built so far. english: {id: English}.
    log: the EBOOT writes are added to it (offset, original bytes, new bytes, writer)."""
    changes["EBOOT.ELF"] = eboot(changes.get("EBOOT.ELF") or read("EBOOT.ELF"), log)
    names = [en for key, en in english.items()
             if key.startswith("menu_outline.lua:") and int(key.split(":")[1], 16) < 0x1500]
    folders = [en for key, en in english.items() if key.startswith("menu_tipslist2.lua:") and en]
    roll = [en for key, en in english.items() if key.startswith("staffroll_ja")]
    for path, patch in ((PHONE + "zan_define.lua", phone_status), (PHONE + "zan_flows.lua", lambda d: farewell(phone_dates(d))),
                        (PHONE + "zan_flowb.lua", lambda d: tickers(directions(subtitles(birthday(d))), rb"txt\[i0\]", 1, "zan_flowb.lua")),
                        (PHONE + "zan_base.lua", lambda d: tickers(phone_subtitles(d), rb"helpObj|help2Obj", 2, "zan_base.lua")),
                        (MENU + "menu_outline.lua", lambda d: recap(d, names)),
                        (MENU + "menu_tipslist2.lua", lambda d: filters(d, folders)),
                        (MENU + "menu_tutorial.lua", guide),
                        (MENU + "menu_tip.lua", lambda d: tips(d, "menu_tip.lua")),
                        (MENU + "menu_tipslist4.lua", lambda d: tips(d, "menu_tipslist4.lua")),
                        (MENU + "menu_staffroll.lua", lambda d: staffroll(d, roll))):
        changes[path] = patch(changes.get(path) or read(path))
