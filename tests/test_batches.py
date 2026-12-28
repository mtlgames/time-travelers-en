"""The translator view, the row breaks and the string the build inserts. Needs no disc."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import batches_core as core
import gametext
import layout


def raw(jp, box, id="x.cfg.bin:0", form="nul", notes="", max=None):
    return dict(id=id, jp=jp, box=box, form=form, notes=notes, max=max, status="todo", en="")


SPEECH = raw(r"[神谷/かみや]「<WV30>[邪魔/じゃま]するな！\n[俺/おれ]は<TIP12>[現実/リアル]</TIP>だ」", "event", "P01A_0000:0")


def test_view():
    assert gametext.view(SPEECH) == {"speaker": "神谷", "form": "speech",
                                     "jp": "<WV30>邪魔するな！ / 俺は<TIP12>現実(リアル)</TIP>だ"}
    page = gametext.view(raw(r"＊＊[男/おとこ]は\n[走/はし]った。\n<B>２[度/ど]。", "event"))
    assert page == {"speaker": "", "form": "narration", "jp": "男は走った。<B>2度。"}


def test_compose():
    long = "<WV30>Get out of my way! I have to stop that bus right now, <TIP12>whatever</TIP> it takes."
    made = gametext.compose(SPEECH, long)
    assert made.startswith("Kamiya「<WV30>Get out") and made.endswith("takes.」") and made.count(r"\n") == 1
    ending = raw("Ｎｏ．１４　[雨/あめ]", "ending", "tt1.scn:1")
    assert gametext.compose(ending, "Rain") == "No. 14　Rain"
    assert gametext.compose(raw("……", "phone_response", "a.bin:1"), "") == "......"
    hint = gametext.compose(raw("あ", "hint", "tt1.scn:2"), "word " * 15 + "end.")
    assert "\n" in hint and "\\n" not in hint
    count, spaces = layout.inset("TIP063_ja.cfg.bin:000050")
    assert (count, spaces) == (5, 43)  # a landscape picture, 219 px wide and 128 px down
    media = gametext.compose(raw(":texture=#/tip/a.xa:pos=32,40:あ", "tip", "TIP063_ja.cfg.bin:000050"), "word " * 50 + "end.")
    assert media.startswith(":texture=#/tip/a.xa:pos=32,40:" + " " * spaces + "word")
    assert media.count(" " * spaces) == count


def test_rows():
    text = "The professor said that he would be back at the lab by six, no matter what happened to us."
    made = layout.rows("event", text)
    assert " ".join(made) == text and all(layout.pixels(r, "event") <= 320 for r in made)
    assert layout.problems("choice", text)
    assert layout.rows("narration", "One. <B>Two.") == ["One. <B>Two."]


@pytest.mark.parametrize("en, problem", [
    ("<WV30>Move! I am <TIP12>real</TIP>.", None),
    ("Move! I am <TIP12>real</TIP>.", "control codes"),
    ("<WV30>Move! I am <TIP12>“real”</TIP>.", "unencodable"),
    ("<WV30>" + "Move over now! " * 12 + "<TIP12>real</TIP>", "rows"),
    ("<WV30>Kamiya「Move! <TIP12>real</TIP>」", "only the spoken words")])
def test_check(en, problem):
    seen = gametext.view(SPEECH)
    entry = dict(seen, id="P01A_0000:0", en="", box="event", bytes=None, notes="", _row=SPEECH)
    found = "; ".join(core.problems(entry, en, []))
    assert problem in found if problem else not found


def test_repeats_share_one_translation():
    first = batches.firsts()
    calls = [e for path, _, es in batches.loaded() if path.parent.name == "call" for e in es]
    keys = {batches.same(e) for e in calls}
    assert len(keys) < len(calls) and all(first[k] for k in keys)
    assert all(batches.gametext.speakers().get(e["speaker"]) for _, _, es in batches.loaded() for e in es if e["speaker"])
