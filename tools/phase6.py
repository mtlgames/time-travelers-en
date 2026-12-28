"""Phase 6 done-when in one command, exit 0 only when all of it holds:

    python -X utf8 tools/phase6.py

- `batches.py check` and `lint`: the whole script is English, within its boxes, codes and glossary kept
- every batch has a whole review report (work/review)
- `qa_gate.py check`: every chapter has a current story-pass verdict ok or fixed
- `gfx.py check`: every redrawn texture is drawn, changed and fits; and every file of the graphics survey
  (docs/re/graphics.md) is among the files the redraws change
- `movie.py check`: every movie with burned-in Japanese is rebuilt and readable

The movies come from work/mov/cache when their text did not change (a new avant_title takes about 5 minutes).
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

import gfx

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
MENU = """caution.xa autosave_caution.xa fiction.xa a_story_with_you.xa title_new.xa chara_sellect.xa modeselect.xa
 optionmenu saveloadmenu tiplistmenu tipview helplistmenu helpview timestoplistmenu timetravel_chart.xa
 timetravel_chart_tex avantlist tutorial navi.xa text_outline_chara qte_skip qte_rhythm goodchoice_untimelock control_a
 control_b control_c""".split()
STORY = """m07a_5000_c1 m07a_5010_c1 m07a_6000_c1 m07a_6000_c2 c01a_0010_c7 c03a_3240_c11 h02b_3180 s04b_0100_c r03a_0210_c3
 i02a_0000_c3 i02a_0010_c2 i02a_0020_c4 i02a_0030_c3 i02a_0040_c2 c03a_3000_c5 h03a_0110_c6 c01a_1122_c2 c01a_1122_c5
 h03a_1120_c5 m07a_6000_c5 m07a_6000_c7 m07a_6000_c10 m07a_6000_c15 r03a_2510 r03b_0400_c8 ef_m07a_5000_c00300
 ef_a01a_0030_c05100 c05a_0040_c1 c05a_2080_c3 c05a_2080_c5 c05a_3010_c3 c05a_3030_c31 c05a_3030_c4 c05a_3040_c1
 r05a_3010_c105 r05a_3010_c3. r05a_3010_c31 r05a_3010_c63""".split()
TIPS = "0310 0410 0640 0650 1010 1190 1240 1310 1760 2060 2930 3000".split()
PHONE = "birthday call.xa couthion cstm diary dress mail.xa navi.xa select skip telephone.xa telop01 telop02 op_window".split()
COUNTS = {"qte_telop": 18, "mainmenu_": 6, "/sp_d0": 11}   # name part: how many files at least


def uncovered():
    done = [p.lower() for p in gfx.edits()]
    menu = [p for p in done if "/menu/" in p]
    want = [(menu, "/" + n) for n in MENU] + [(done, n) for n in STORY] + [(done, f"tip/tip{n}") for n in TIPS]
    want += [([p for p in done if "/ttp/" in p], "/" + n) for n in PHONE]
    bad = [f"survey: no redraw of {name}" for files, name in want if not any(name in p for p in files)]
    for name, least in COUNTS.items():
        n = sum(name in p for p in done)
        if n < least:
            bad.append(f"survey: {n} files of {name}, not {least}")
    captions = [p for p in done if "/telop/" in p and p.rsplit("/", 1)[1][:2] in ("mc", "sb")]
    if len(captions) < 24:
        bad.append(f"survey: {len(captions)} name captions, not 24")
    return bad


def unreviewed():
    """Batches without a whole report: a review agent that died leaves an empty or cut one behind."""
    bad = []
    for batch in sorted((ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv")):
        report = ROOT / "work/review" / f"{batch.stem}.md"
        if not report.exists() or "# Assessment" not in report.read_text(encoding="utf-8"):
            bad.append(f"review: no whole report for {batch.stem}")
    return bad


def run(*cmd):
    p = subprocess.run(PY + [str(c) for c in cmd], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (p.stdout + p.stderr).strip().splitlines()
    return p.returncode, "\n".join(out[-(30 if p.returncode else 1):])


def main():
    jobs = {
        "script": ("tools/batches.py", "check"),
        "lint": ("tools/batches.py", "lint"),
        "story pass": ("tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"),
        "graphics": ("tools/gfx.py", "check"),
        "movies": ("tools/movie.py", "check"),
    }
    failed = False
    with ThreadPoolExecutor(3) as pool:
        for name, (code, out) in zip(jobs, pool.map(lambda cmd: run(*cmd), jobs.values())):
            print(f"== {name}: {'ok' if code == 0 else f'FAIL ({code})'}\n{out}", flush=True)
            failed |= code != 0
    for name, bad in (("batch reviews", unreviewed()), ("survey", uncovered())):
        print(f"== {name}: {'FAIL' if bad else 'ok'}", *bad, sep="\n")
        failed |= bool(bad)
    return failed


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
