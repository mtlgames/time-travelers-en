"""The phase 7 gate's own checks, and the widths it guards. Needs no disc."""
import json
from pathlib import Path
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import disc
import disc_check
import gametext
import jp_scan
import layout
import marker
import reserve

ENTRIES = {e["id"]: e for p in (ROOT / "script").rglob("*.json") for e in json.loads(p.read_bytes())["entries"]}


def test_program_changes_stay_in_the_ranges():
    original = bytes(range(64))
    built = bytearray(original)
    built[8:10] = b"ok"
    allowed, log = [range(8, 12)], [(8, original[8:10], b"ok", "text")]
    assert disc_check.program_problems(original, bytes(built), allowed, log) == []
    built[40] ^= 1  # an unrelated byte
    found = disc_check.program_problems(original, bytes(built), allowed, log)
    assert any("outside the allowed ranges" in f for f in found) and any("write log" in f for f in found)
    stray = log + [(40, original[40:41], bytes(built[40:41]), "stray")]  # logging it does not allow it
    assert any("leaves the allowed ranges" in f for f in disc_check.program_problems(original, bytes(built), allowed, stray))


def record(name, sector, size):
    body = bytes([0]) + disc._both(sector) + disc._both(size) + bytes(14) + bytes([len(name)]) + name
    return bytes([len(body) + 1]) + body


def mini_iso(path, files):
    """A disc of [(name, sector, content)]: volume descriptor at 16, its root directory at 18."""
    image = bytearray(disc.SECTOR * (max(s + len(c) // disc.SECTOR + 1 for _, s, c in files)))
    root = b"".join(record(name, sector, len(data)) for name, sector, data in files)
    pvd = disc.PVD
    image[pvd:pvd + 6] = b"\x01CD001"
    image[pvd + 80:pvd + 88] = disc._both(len(image) // disc.SECTOR)
    head = record(b"\0", 18, disc.SECTOR)
    image[pvd + 156:pvd + 156 + len(head)] = head
    image[18 * disc.SECTOR:18 * disc.SECTOR + len(root)] = root
    for _, sector, data in files:
        image[sector * disc.SECTOR:sector * disc.SECTOR + len(data)] = data
    path.write_bytes(image)
    return image


def test_image_changes_stay_in_the_replaced_files(tmp_path):
    old, new = tmp_path / "a.iso", tmp_path / "b.iso"
    mini_iso(old, [(b"A", 19, b"aaaa"), (b"B", 20, b"bbbb")])
    image = mini_iso(new, [(b"A", 19, b"AAAAAA"), (b"B", 20, b"bbbb")])
    assert disc_check.image_problems(old, new, {"A"}) == []
    for at in (100, disc.PVD + 40, 20 * disc.SECTOR, 20 * disc.SECTOR + 9):  # system area, metadata, other file, slack
        bad = bytearray(image)
        bad[at] ^= 1
        new.write_bytes(bad)
        assert disc_check.image_problems(old, new, {"A"}), hex(at)


def test_code_changes_are_listed_and_data_strings_guarded():
    old = 'a="日本";\nkey="id";\nx(1);\n'.encode("cp932")
    assert disc_check.code_changes("f.lua", old, b'a="Japan";\nkey="id";\nx(1);\n') == ([], [])
    changed, bad = disc_check.code_changes("f.lua", old, b'a="Japan";\nkey="od";\nx(2);\n')
    assert changed == ["f.lua\t-x(1);", "f.lua\t+x(2);"] and len(bad) == 1


@pytest.mark.parametrize("key", sorted(marker.PHONE_DIALOG))
def test_dialogs_have_two_rows(key):
    entry = ENTRIES[key]
    assert marker.group(entry) == "phone_dialog" and gametext.view(entry)["form"] == "phone_dialog"
    rows = gametext.compose(entry, entry["en"]).split("\\n")
    assert len(rows) <= 2 and all(layout.pixels(r, "phone_dialog") <= 330 for r in rows)


@pytest.mark.parametrize("key", sorted(reserve.FIELDS))
def test_rows_hold_the_widest_values(key):
    entry = ENTRIES[key]
    group = marker.group(entry)
    values = [reserve.locations() if f == reserve.LOCATION else f for f in reserve.FIELDS[key]]
    text = gametext.compose(entry, entry["en"]).replace("\\\\n", "\n").replace("\\n", "\n")
    for options in values[:len(layout.VARIABLE.findall(text))]:
        longest = max(options, key=lambda v: layout.pixels(v, group))
        text = layout.VARIABLE.sub(lambda m: longest, text, count=1)
    if group == "system":
        text = text.replace("②", "é")
    for row in text.split("\n"):
        assert layout.pixels(row, group) <= reserve.ONE_LINE.get(key, layout.room(group)), row


def test_the_date_is_reserved_before_the_rows_are_broken():
    entry = ENTRIES["tips.bin:0007a4"]
    first = gametext.compose(entry, entry["en"]).split("\n")[0]
    assert layout.pixels(first.replace("%s", "11/30/2003."), "phone_tips") <= layout.room("phone_tips")
    assert layout.problems("phone_tips", "a %s b") == [
        "1 variables, 0 reserved widths: add the row to tools/reserve.py"]


def test_japanese_left_is_listed_or_fails():
    listed = {("a.lua", "line 1 string 1", "開く"): "log line"}
    assert jp_scan.problems({("a.lua", "line 1 string 1", "開く")}, listed) == []
    assert len(jp_scan.problems({("a.lua", "line 1 string 1", "閉じる")}, listed)) == 2
    again = {("a.lua", "line 1 string 1", "開く"), ("a.lua", "line 2 string 1", "開く")}
    assert len(jp_scan.problems(again, listed)) == 1
    elf = bytearray(160)  # one allocated data section holding a kanji-only string
    struct.pack_into("<I", elf, 32, 52)
    struct.pack_into("<HH", elf, 46, 40, 1)
    struct.pack_into("<6I", elf, 52, 0, 1, 2, 0, 100, 20)
    elf[100:105] = "朝食".encode("cp932") + b"\0"
    assert jp_scan.program(bytes(elf)) == [(100, "朝食")]
    assert all(reason for reason in jp_scan.known().values())


def diary(title, page):
    """A TT Phone diary table of one day: its title at pointer 0x14, its one page at 0x30."""
    strings = [s.encode("cp932") + b"\0" for s in (title, page)]
    start = 16 + 32 + 4
    head = b"TTP_DIAR" + struct.pack("<II", 1, 16) + struct.pack("<8I", 0, start, 48, 1, 0, 0, 0, 0)
    return head + struct.pack("<I", start + len(strings[0])) + b"".join(strings)


def test_an_unused_title_does_not_excuse_the_same_text_on_a_page():
    name = "mem/psp/txt/ttp/table/diary.bin"
    title = "1月1日の日記"
    listed = {(name, "pointer 0x14 string 1", title): "stored title, never drawn"}
    assert jp_scan.problems(jp_scan.occurrences(name, diary(title, "Page")), listed) == []
    found = jp_scan.problems(jp_scan.occurrences(name, diary(title, title)), listed)
    assert found == [f"Japanese left: {name} pointer 0x30 string 1 {title!r}"]


def chart(title):
    """A flow chart of one 512-byte record: title slot, then the event id."""
    record = title.ljust(92, b"\0") + b"P01A_0000".ljust(420, b"\0")
    return bytes(12) + struct.pack("<III", 1, 24, 24 + 512) + record


def test_a_chart_changes_only_its_title_slots_by_logged_writes():
    original, built = chart(b"old title"), bytearray(chart(b"new"))
    writes = [(24, original[24:34], bytes(built[24:34]), "title")]
    assert disc_check.chart_problems("tt1.flo", original, bytes(built), writes) == []
    built[24 + 92 + 2] = ord("2")  # the event id the title belongs to
    found = disc_check.chart_problems("tt1.flo", original, bytes(built), writes)
    assert any("outside the title slots" in f for f in found) and any("write log" in f for f in found)
    built = bytearray(chart(b"new"))
    built[24 + 50] = 1  # inside the slot, but nobody wrote it
    assert any("write log" in f for f in disc_check.chart_problems("tt1.flo", original, bytes(built), writes))


@pytest.mark.parametrize("key", ["S04B_0150:11", "S04B_1100a:1", "S04B_1100a:8", "S04B_1100:7"])
def test_symbol_runs_break_into_rows_that_fit(key):
    entry = ENTRIES[key]
    rows = gametext.shown(entry)
    assert len(rows) == 2 and gametext.composed_problems(entry) == []
    assert all(layout.pixels(r, "event") <= 320 for r in rows)
    assert "".join(rows) == gametext.automatic(gametext.view(entry)["jp"])


def test_composed_rows_without_english_are_checked(monkeypatch):
    monkeypatch.setattr(layout, "symbols", lambda row: False)  # the breaker as it was
    assert any("limit is 320" in p for p in gametext.composed_problems(ENTRIES["S04B_1100a:1"]))
