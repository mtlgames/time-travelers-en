"""What TT Phone and the save dialogs put into %s and %d, per string id and per field, so rows are broken and checked
for the widest value that can appear (zan_flows.lua, zan_flowb.lua, patches.py)."""
import functools
import json
from pathlib import Path

import layout

ROOT = Path(__file__).resolve().parents[1]
DIGITS = "0123456789"
YEAR = [d * 4 for d in DIGITS]
MONTH = [str(n) for n in range(1, 13)]
DAY = [str(n) for n in range(1, 32)]
DATE = [f"{m}/{d}/{y}." for m in MONTH for d in DAY for y in YEAR]  # patches.phone_dates
BIRTHDAY = [f"{m}/{d}" for m in MONTH for d in DAY]                 # patches.birthday
KIND = ["NEWS", "BLOG", "TERM", "GUIDE"]
KBYTES = [d * 5 for d in DIGITS]
LOCATION = "location"  # a cTextBg* name of zan_define.lua, read from script/

FIELDS = {
    **{key: (YEAR,) for key in (
        "sp_a01.bin:000290", "sp_a02.bin:000150", "sp_b01.bin:000150", "sp_b01.bin:000160", "sp_b02.bin:0003a0",
        "sp_b03.bin:000110", "sp_b05.bin:000140", "diary.bin:0015b8", "tips.bin:00005c")},
    **{f"tips.bin:{at}": (DAY,) for at in (
        "0007bc", "0007c8", "0008dc", "0008ec", "0008fc", "000988", "00098c", "000998", "0009bc", "0009c8")},
    "tips.bin:0007a4": (DATE,),
    "sp_z01.bin:000140": (BIRTHDAY,),
    "zan_define.lua:000ce6": (MONTH, DAY),
    "zan_define.lua:000d36": (MONTH, DAY, LOCATION),
    "zan_define.lua:00273b": (KIND,),
    "zan_flows.lua:014fa6": (MONTH, DAY),
    "zan_flows.lua:01528e": (MONTH, DAY),
    **{f"EBOOT.ELF:{at}": (KBYTES,) for at in ("2bfe3c", "2c27a4", "2c2928")},
}
# A list title the game draws on one line: never broken. The widest original,
# "2002年12月31日　　　カラオケボックスでの会話", is 324 px.
ONE_LINE = {"zan_define.lua:000d36": 324}
# Texts that run past in one row, whatever their length: the hints in the page headers (zan_base.lua, this.navi) and
# Mikoto's status (zan_define.lua, this.string). A break would hang the rest below the bar. 127 characters at most (TICKER_ROOM).
TICKERS = ((0x4C1, 0x77D), (0xA94, 0xA94), (0xDA4, 0x1D7B))
TICKER_WIDTH, TICKER_ROOM = 9999, 128


def one_line(key):
    """The width of a text the game never breaks, or None."""
    name, _, at = key.partition(":")
    if name == "zan_define.lua" and any(first <= int(at, 16) <= last for first, last in TICKERS):
        return TICKER_WIDTH
    return ONE_LINE.get(key)


@functools.cache
def locations():
    bank = json.loads((ROOT / "script/lua/zan_define.json").read_text(encoding="utf-8"))
    return [e["en"] for e in bank["entries"] if 0x137 <= int(e["id"].split(":")[1], 16) <= 0x426]


@functools.cache
def widest(key, group):
    """Pixels of the widest value of each variable of a row."""
    return tuple(max(layout.pixels(v, group) for v in (locations() if field == LOCATION else field))
                 for field in FIELDS.get(key, ()))


def options(key, group):
    """The keyword arguments layout.rows and layout.problems take for a row."""
    return {"reserve": widest(key, group), "one_line": one_line(key),
            "beside": layout.inset(key) if group == "tip_media" else None}
