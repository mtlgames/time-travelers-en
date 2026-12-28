"""The pieces of the English build that need no game files."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import insert
import translate


def test_paged_splits_and_reopens_a_colour():
    text = "\n".join(["<C#FF0000>a", "b", "c", "d", "e", "f</C>", "g"])
    assert translate.paged(text) == ["<C#FF0000>a\nb\nc\nd\ne</C>", "<C#FF0000>f</C>\ng"]
    assert translate.paged("one") == ["one"]


def test_diary_table_takes_more_pages():
    # One entry with one title and one page: header, a 32-byte row, the page list, the strings.
    start = 16 + 32 + 4
    data = b"TTP_DIAR" + struct.pack("<II", 1, 16) + struct.pack("<8I", 7, start, 48, 1, 0, 0, 0, 0)
    data += struct.pack("<I", start + 2) + b"t\0p\0"
    out = insert.pages(data, "diary", [({"ptr": 20}, [b"title"]), ({"ptr": 48}, [b"first", b"second"])])
    record = struct.unpack_from("<8I", out, 16)
    assert record[3] == 2
    texts = [out[p:out.index(0, p)] for p in struct.unpack_from("<2I", out, record[2])]
    assert texts == [b"first", b"second"]


def test_literal_rows_escape_their_quote():
    data = b'x="abc"'
    entry = {"id": "a", "form": "literal", "offset": 3}
    assert translate.encode(entry, 'say "hi"', data) == b'say \\"hi\\"'
