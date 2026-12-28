"""Pure parts of the warp tool: route repeats, the scene list's shape, the translation-proof table pattern."""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools/debug"))
sys.path.append(str(ROOT / "tools"))
import warp  # noqa: E402


def test_expand_repeats_a_block():
    assert warp.expand("a;2*{b;c};d") == "a;b;c;b;c;d"


def test_scene_list_parses():
    rows = warp.read_scenes(ROOT / "tools/debug/scenes.tsv")
    assert rows and all(event == "-" or re.fullmatch(r"\w{1,23}", event) for _, event, _, _ in rows)


def cfg(string_offset):
    """One text entry (int, string offset) and a one-string table."""
    entry = struct.pack("<IB", 0x58ECE6D7, 2) + bytes([0b0001]) + b"\0\0" + struct.pack("<2i", 7, string_offset)
    return struct.pack("<4I", 1, 16 + len(entry), 8, 1) + entry + b"text\0\0\0\0"


def test_table_pattern_ignores_string_offsets_only():
    pattern = warp.table_pattern(cfg(0))
    assert re.search(pattern, cfg(123))
    assert not re.search(pattern, cfg(0).replace(struct.pack("<i", 7), struct.pack("<i", 8)))
    assert warp.text_entries(cfg(0)) == [16 + 8 + 4]
