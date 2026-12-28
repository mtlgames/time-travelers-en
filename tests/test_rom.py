"""rom.sha1 names the dump the project is built on, and check_rom refuses anything else."""
import hashlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom

ROM = ROOT / "rom/Time Travelers.iso"


@pytest.mark.skipif(not ROM.exists(), reason="no dump in rom/")
def test_dump_is_the_listed_one():
    check_rom.check()


def test_wrong_dump_is_refused(tmp_path):
    listing = tmp_path / "rom.sha1"
    wrong = hashlib.sha1(b"another file").hexdigest()
    listing.write_text(f"{wrong}  rom.sha1\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        check_rom.check(listing)
