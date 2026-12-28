"""Structural tests independent of a disc dump or PPSSPP."""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import edited_disc
import insert
import marker
import widths
from unpack import unlayla


def test_storage():
    for n in [1, 255, 256, 274, 300, 2048, 67000]:
        data = (bytes(range(256)) + b"Quick!" * n)[:n]
        block = edited_disc.compress(data)
        assert block == data or unlayla(block) == data
        if n > 1000:
            assert len(block) < n


def test_tags():
    assert len({marker.tag(i) for i in range(20000)}) == 20000


def test_shared_text():
    # Two three-field cfg records address one text. Translate the references independently.
    data = struct.pack("<4I", 2, 56, 2, 1)
    data += 2 * struct.pack("<IBB2x3I", 0x58ECE6D7, 3, 5, 0, 0, 0)
    data += b"x\0" + bytes([255]) * 6
    result = insert.config(data, {32: b"A", 52: b"Second"})
    assert result[56:65] == b"A\0Second\0"
    assert struct.unpack_from("<II", result, 8) == (9, 2)
    assert struct.unpack_from("<I", result, 52)[0] == 2
    assert len(result) % 16 == 0


def test_direct_clears_its_tail_and_preserves_neighbors():
    data = b"abc\0rest"
    e = {"id": "a", "size": 3, "offset": 0, "form": "nul", "max": 3, "status": "todo"}
    log = []
    assert insert.direct(data, [(e, b"x")], log) == b"x\0\0\0rest"
    assert log == [(0, b"abc\0", b"x\0\0\0", "a")]
    assert insert.direct(data, [(dict(e, status="data"), b"x")]) == data


def test_scenario_offsets_and_groups():
    source = bytearray(160)
    struct.pack_into("<3I", source, 48, 112, 130, 140)
    rows = [({"ptr": ptr, "box": group}, raw) for ptr, group, raw in [
        (64, "choice", b"A"), (64, "choice", b"Long answer"), (68, "choice", b"B"),
        (72, "ending", b"Ending"), (76, "hint", b"Hint")]]
    result = insert.scenario(source, rows)
    choices, endings, hints = struct.unpack_from("<3I", result, 48)
    assert result[choices:endings] == b"A\0Long answer\0B\0"
    assert result[endings:hints] == b"Ending\0"
    assert result[hints:] == b"Hint\0"
    assert struct.unpack_from("<4I", result, 64) == (0, 14, 0, 0)


def test_phone_aliases_and_padding():
    source = bytes(48)
    rows = [({"ptr": 0, "offset": 32}, b"one"), ({"ptr": 4, "offset": 32}, b"two")]
    result = insert.phone(source, rows, True)
    assert len(result) == 48
    assert struct.unpack_from("<2I", result) == (32, 36)
    assert result[32:40] == b"one\0two\0"


def test_visible_text_and_printable_set():
    assert widths.drawn("Alice「[ABC] <TIP7>Here</TIP>」", "event") == "[ABC] Here"
    assert widths.drawn(r":texture=#/tip/test.xa:pos=32,40:Hi\n[世/せ]界", "tip_media") == "Hi\n世界"
    assert widths.drawn("Ｎｏ．１　[4QE] Text", "stop_list") == "[4QE] Text"
    assert widths.drawn("<BLANK16>%d", "phone_ui") == "    12"
    actual = ""
    for name, (start, end) in marker.TORTURE.items():
        e = {"id": name, "box": "event", "jp": "＊＊", "status": "todo"}
        text = marker.marker(e, 0)
        assert text.startswith("＊＊[000]  ")
        actual += text[9:9 + end - start]
    assert actual == "".join(map(chr, range(32, 127))).translate(marker.LITERAL)
