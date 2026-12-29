"""Texture and archive writers. The archive tests need work/extract (tools/unpack.py)."""
from pathlib import Path
import struct
import sys

from PIL import Image, ImageChops, ImageDraw
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import level5

MENU = ROOT / "work/extract/mem/psp/menu"
needs_disc = pytest.mark.skipif(not MENU.is_dir(), reason="run tools/unpack.py first")


def test_compress():
    skewed = bytes([0, 1, 2, 3, 4, 5, 6, 7] * 400 + list(range(256)))
    for data in (b"", b"abc", b"abc" * 5000, bytes(range(256)) * 40, bytes(20000), skewed):
        assert level5.decompress(level5.compress(data)) == data
    # Data LZ10 can't shrink falls back to Huffman-8 (method 3) when smaller than raw.
    noisy = bytes((i * 37 + (i // 3)) & 15 for i in range(4096))
    packed = level5.compress(noisy)
    assert level5.decompress(packed) == noisy and len(packed) < len(noisy)


@needs_disc
def test_repack_is_identical():
    paths = sorted(p for p in MENU.glob("*.x[ac]"))[::6]
    assert len(paths) > 8
    for path in paths:
        data = path.read_bytes()
        assert level5.repack(data, {}) == data, path


@needs_disc
@pytest.mark.parametrize("path, name", [("mem/psp/menu/qte_telop01.xa", "000.xi"),
                                        ("sep/C05/psp/map/bg360a_3.xc", "000.xi")])  # 8-bit, 32-bit
def test_encode(path, name):
    data = dict(level5.xpck((ROOT / "work/extract" / path).read_bytes()))[name]
    before = level5.imgp(data)
    assert ImageChops.difference(level5.imgp(level5.encode(data, before)), before).getbbox() is None
    after = before.copy()
    ImageDraw.Draw(after).rectangle((8, 4, 40, 20), fill=(255, 0, 0, 255))
    made = level5.imgp(level5.encode(data, after))
    assert ImageChops.difference(made, after).getbbox() is None


def test_quantize_keeps_unchanged_pixels():
    before = Image.new("RGBA", (64, 64), (10, 20, 30, 255))
    after = before.copy()
    for x in range(64):
        for y in range(16):
            after.putpixel((x, y), (x * 4, y * 16, (x * y) % 256, 255))
    palette, pixels = level5.quantize(after, before)
    colours = struct.unpack("<256I", palette)
    assert all(colours[p] == 0xFF1E140A for p in pixels[16 * 64:])
    error = [max(abs((colours[p] >> s & 255) - c) for s, c in zip((0, 8, 16), after.getpixel((i % 64, i // 64))))
             for i, p in enumerate(pixels[:16 * 64])]
    assert sum(error) / len(error) < 12


@needs_disc
def test_move():
    data = (MENU / "qte_telop01.xa").read_bytes()
    assert level5.sprites(data) == [("000.pbi", [(95, -4, 372, 40, -145, -36, 132, 8)])]
    wide = level5.move(data, {("000.pbi", 0): (40, None, 430, None, -200, None, 190, None)})
    assert level5.sprites(wide) == [("000.pbi", [(40, -4, 430, 40, -200, -36, 190, 8)])]
    assert level5.move(data, {}).count(b"XPVB") == 1


@needs_disc
def test_packed_fonts_decode_identically():
    import latin
    root = ROOT / "work/extract"
    packed_fonts, raw_fonts = latin.fonts(root, pack=True), latin.fonts(root, pack=False)
    assert packed_fonts.keys() == raw_fonts.keys()
    for name in sorted(packed_fonts):
        a, b = dict(level5.xpck(packed_fonts[name])), dict(level5.xpck(raw_fonts[name]))
        assert latin.tables(a["FNT.bin"]) == latin.tables(b["FNT.bin"]), name
        for part in sorted(k for k in a if k.endswith(".xi")):
            assert level5.imgp(a[part]).tobytes() == level5.imgp(b[part]).tobytes(), f"{name}:{part}"
