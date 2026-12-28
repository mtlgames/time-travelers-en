"""The phase 3 gate always builds a fresh disc, even after the English build exists."""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import disc


@pytest.mark.slow
def test_identity(tmp_path):
    output = tmp_path / "identity.iso"
    assert build.build(output) == (14, 38, 23040)
    with output.open("rb") as f:
        digest = hashlib.file_digest(f, "sha1").hexdigest()
    assert digest == (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()[-1].split()[0]


def test_comparison_reports_first_change_or_truncation(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"abc")
    for changed in (b"abX", b"ab"):
        b.write_bytes(changed)
        with pytest.raises(ValueError, match="at 0x2"):
            build.identical(a, b)


def test_repack_uses_extracted_files_and_keeps_gaps(tmp_path, monkeypatch):
    src, out = tmp_path / "source", tmp_path / "out"
    offset = 20 * disc.SECTOR
    files = [disc.File("payload", offset, 4, 18 * disc.SECTOR)]
    monkeypatch.setattr(disc, "listing", lambda f: files)
    src.write_bytes(b"\0" * (offset - 3) + b"gaporig" + b"!" * (disc.SECTOR - 4))
    disc.extract(src, tmp_path)
    payload = tmp_path / "payload"
    assert payload.read_bytes() == b"orig"
    payload.write_bytes(b"edit")
    disc.repack(src, tmp_path, out)
    assert out.read_bytes()[offset - 3:] == b"gapedit" + b"!" * (disc.SECTOR - 4)
    payload.write_bytes(b"longer")
    with pytest.raises(ValueError, match="size changed"):
        disc.repack(src, tmp_path, out)
