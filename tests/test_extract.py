"""Phase 4. Reproduce every source field from the original disc, including all aliases."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom
import extract
import text_literals
import text_pools
import unpack


COUNTS = {
    "event": 8811, "tip": 447, "tip_title": 447, "help": 54, "outline": 62,
    "tutorial": 137, "staffroll": 377, "chart": 589, "choice": 201, "ending": 74,
    "hint": 74, "phone_call": 4207, "phone_response": 1924, "phone_mail_reply": 392,
    "phone_diary": 355, "phone_mail": 251, "phone_mail_title": 177, "phone_tips": 152,
    "phone_diary_title": 149, "phone_tips_title": 60, "menu": 471, "phone_ui": 279,
    "qte": 128, "phone_credits": 79, "system": 44, "tip_category": 14, "format": 13,
    "chapter": 12, "character": 6, "navigation": 3, "diagnostic": 3,
}


def test_pool_requires_complete_ranges():
    b = b"metaone\0two\0"
    text_pools.pool(b, 4, len(b), [4, 8])
    for pointers in [[8], [4], [4, 6, 8], [4, 9]]:
        with pytest.raises(ValueError):
            text_pools.pool(b, 4, len(b), pointers)


def test_no_clobber(tmp_path):
    path = tmp_path / "event/a.json"
    path.parent.mkdir()
    original = b'{"en":"keep this"}'
    path.write_bytes(original)
    assert extract.dump({"event/a": {}, "event/b": {}}, tmp_path) == 1
    assert path.read_bytes() == original


def test_lua_offsets_and_comments():
    b = ('-- "無視"\n--[[\n"除外"\n]]\nDialog("表", string.char(0x82,0xcd,0x82,0xa2))').encode("cp932")
    spans = text_literals.lua(b, Path("menu.lua"))
    rows = [extract.row("test", b, s, "vi") for s in spans]
    assert [r["jp"] for r in rows] == ["表", "はい"]
    assert all(r["vi"] == "" for r in rows)
    assert rows[1]["offset"] == b.index(b"0x82")


def test_codec_escapes_and_punctuation():
    for raw in [b"\x81", "　……！！　".encode("cp932"), b"\xfa\x40", b"\n\\n"]:
        text, used = extract.JP.decode(raw, length=len(raw))
        assert used == len(raw) and extract.JP.encode(text) == raw


def check_executable(b, rows):
    # Also scan across non-NUL boundaries, e.g. the first text log chapter and chart navigation.
    covered = {i for r in rows for i in range(r["offset"], r["offset"] + r["size"])}
    runs = re.compile(rb"(?:\x82[\x4f-\x58\x60-\x79\x81-\x9a\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){2,}")
    for m in runs.finditer(b, 0x2BFD00, 0x2D6E90):
        assert set(range(*m.span())) <= covered, hex(m.start())
    errors = [r for r in rows if r["form"] == "utf8"]
    assert len(errors) == 7
    for r in errors:
        assert b[r["offset"]:r["offset"] + r["size"]].decode("utf8") == r["jp"]


def check_inventory(root, docs):
    sources = {doc["source"] for doc in docs.values()}
    aliases = {p for doc in docs.values() for p in doc["copies"]}
    assert not sources & aliases
    for pattern, count in [("mem/psp/txt/*/*.bin", 510), ("mem/psp/txt/event/pck/*.pck", 35),
                           ("sep/*/psp/txt/event/pck/*.pck", 35), ("mem/psp/script/*.scn", 9),
                           ("sep/TTP/psp/ttp/call/*.bin", 304), ("sep/*/psp/script/lua/*/*.qte", 42)]:
        files = {p.relative_to(root).as_posix() for p in root.glob(pattern)}
        assert len(files) == count and files <= sources | aliases, pattern
    # The other TTP table is a calendar of 96 one-byte IDs per day.
    calendar = (root / "sep/TTP/psp/ttp/table/event.bin").read_bytes()
    assert calendar[:8] == b"TTP_EVT\0" and len(calendar) == 112 + 365 * 96
    assert max(calendar[112:]) == 40
    # Independently enumerate every used FLO title and every SCN pool boundary.
    chart = (root / docs["chart"]["source"]).read_bytes()
    assert {s["offset"] for s in docs["chart"]["entries"]} == {
        i for i in range(0x11440, len(chart), 512) if chart[i]}
    scenario = (root / docs["scenario"]["source"]).read_bytes()
    assert {s["offset"] for s in docs["scenario"]["entries"]} == {
        i for i in range(0x2380D, len(scenario)) if i == 0x2380D or not scenario[i - 1]}


@pytest.mark.slow
def test_disc_roundtrip_and_coverage(tmp_path):
    check_rom.check()
    unpack.main(tmp_path)
    docs = extract.collect(tmp_path)
    check_inventory(tmp_path, docs)
    paths = {p.relative_to(extract.SCRIPT).as_posix() for p in extract.SCRIPT.rglob("*.json")}
    assert paths == {name + ".json" for name in docs}
    assert len(docs) == 940
    counts, physical = Counter(), set()
    copies = 0
    for name, doc in docs.items():
        path = extract.SCRIPT / (name + ".json")
        saved = json.loads(path.read_text(encoding="utf8"))
        assert saved["source"] == doc["source"] and saved["copies"] == doc["copies"], name
        copies += len(doc["copies"])
        if name.startswith("event/"):
            assert len(doc["copies"]) == 1
        if name == "scenario":
            assert len(doc["copies"]) == 8
        if name == "system":
            check_executable((tmp_path / doc["source"]).read_bytes(), doc["entries"])
        for actual, expected in zip(saved["entries"], doc["entries"], strict=True):
            for key in ("id", "offset", "size", "ptr", "form", "jp"):
                assert actual[key] == expected[key], (name, expected["id"], key)
            assert isinstance(actual["en"], str)
            assert not re.search(r"\[[0-9A-F]{2}\]", actual["jp"]), actual["id"]
            if expected["status"] == "data":
                assert actual["status"] == "data"
            counts[expected["box"]] += 1
            physical.add((doc["source"], expected["offset"]))
    assert counts == COUNTS
    assert copies == 47 and len(physical) == 19908
    print(f"{sum(counts.values())} entries, {len(physical)} source positions, {copies} file copies verified")
