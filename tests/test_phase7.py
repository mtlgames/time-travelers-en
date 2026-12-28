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
    listed = {("a.lua", "開く"): "log line"}
    assert jp_scan.problems({("a.lua", "開く")}, listed) == []
    assert len(jp_scan.problems({("a.lua", "閉じる")}, listed)) == 2
    elf = bytearray(160)  # one allocated data section holding a kanji-only string
    struct.pack_into("<I", elf, 32, 52)
    struct.pack_into("<HH", elf, 46, 40, 1)
    struct.pack_into("<6I", elf, 52, 0, 1, 2, 0, 100, 20)
    elf[100:105] = "朝食".encode("cp932") + b"\0"
    assert jp_scan.program(bytes(elf)) == [(100, "朝食")]
    assert all(reason for reason in jp_scan.known().values())
