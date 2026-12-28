"""The movie texts: every subtitle and card fits its box, every preview has its 15 cards. No movie is rendered here
(`tools/movie.py check` does that). Needs work/extract (tools/unpack.py)."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
movie = pytest.importorskip("movie")

pytestmark = pytest.mark.skipif(not movie.DISC.is_file(), reason="run tools/unpack.py first")


def test_texts_fit():
    todo = movie.cues()
    assert len(todo) == 13
    assert movie.misfits(todo) == []


def test_previews_are_complete():
    rows = [line.split("\t") for line in (ROOT / "gfx/previews.tsv").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")]
    cards = {(name, card) for name, card, _ in rows if name.startswith("yokoku_")}
    assert len(cards) == 75 == 5 * movie.tilt.CARDS
