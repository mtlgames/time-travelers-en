"""The Text Log patch writes only where the loader and the rest of the program never look."""
from pathlib import Path
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import logwrap

EBOOT = ROOT / "work/extract/EBOOT.ELF"
BASE, START, TEXT = 0x8804000, 0xA0, 0x2B4ED4
RELOCATIONS, SIZE = 0x2F6100, 0xD50C8
BRANCHES = {1, 4, 5, 6, 7, 20, 21, 22, 23}


@pytest.mark.skipif(not EBOOT.exists(), reason="needs the unpacked disc")
def test_nothing_else_uses_the_patched_words():
    data = EBOOT.read_bytes()
    new = logwrap.words(data)
    text = struct.unpack_from(f"<{TEXT // 4}I", data, START)
    targets = set()
    for i in range(RELOCATIONS, RELOCATIONS + SIZE, 8):
        at, info = struct.unpack_from("<II", data, i)
        if info >> 8 & 0xFF:
            continue
        assert BASE + at not in new
        word, = struct.unpack_from("<I", data, START + at)
        if info & 0xFF == 4:
            targets.add(BASE + ((word & 0x3FFFFFF) << 2))
        elif info & 0xFF == 2:
            targets.add(BASE + word)
    for i, word in enumerate(text):
        if BASE + 4 * i not in new and (word >> 26 in BRANCHES or word >> 26 == 17 and word >> 21 & 31 == 8):
            targets.add(BASE + 4 * (i + 1 + ((word & 0xFFFF ^ 0x8000) - 0x8000)))
    # the flag code is entered at its first two words, which stay a load of the same flag and its successor
    assert {t for t in targets if t in new} == {logwrap.FLAGS, logwrap.FLAGS + 4}
    old, first = new[logwrap.FLAGS]
    assert old == first
    # the join's space goes into code that only the replaced end-mark compare could reach
    assert text[(0x891692C - BASE) // 4] == 0x10C4001E


def test_assembler():
    assert logwrap.assemble("a:\n addiu sp, sp, -0x20\n bne t0, zero, a\n nop", 0x1000)[1] == [0x27BDFFE0, 0x1500FFFE, 0]
    assert logwrap.encode("ins", ["a0", "a1", "1"], 0, {}) == 0x7CA40844
    with pytest.raises(ValueError):
        logwrap.encode("b", ["100000"], 0x8804000, {})
