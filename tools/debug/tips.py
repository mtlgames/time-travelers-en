"""Every TIPS entry on its own screen, from the unlocked list (stages.py "tip").

    python -X utf8 tools/debug/tips.py [--iso PATH] [--out work/qa/tips] [--ids 63,100-120] [--jobs 3]

OUT/shots/TIP<nnn>.png is named by the number the game draws, TIP<nnn>_zoom.png is its picture, enlarged with Triangle; OUT/strings.txt has every string drawn, for textcover."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import film  # noqa: E402
import stages  # noqa: E402
import textlog  # noqa: E402
import viewer  # noqa: E402
import warp  # noqa: E402

COUNT = 447


def numbers(spec):
    out = set()
    for part in spec.split(","):
        first, _, last = part.partition("-")
        out.update(range(int(first), int(last or first) + 1))
    return sorted(out)


def blocks(ids, size):
    """Runs of entries close enough to step through with R."""
    out = [[ids[0]]]
    for n in ids[1:]:
        if n - out[-1][-1] > 6 or n - out[-1][0] >= size:
            out.append([])
        out[-1].append(n)
    return out


def no_body(raw):
    """--blank: the entry's text is the only long string on the screen."""
    return b" " if len(raw) > 60 else None


def walk(iso, state, out, ids, swap=None):
    run = out / f"run_{ids[0]:03}"
    game = film.preview.resume(iso, run, state)
    rows = (warp.ROOT / "tools/tip_pictures.tsv").read_text(encoding="utf-8").splitlines()
    pictures = {int(row[3:6]) for row in rows if row.startswith("TIP")}
    drawn = []
    try:
        for _ in range((ids[0] - 1) // 5):
            game.play("6 right;14 -")
        for _ in range((ids[0] - 1) % 5):
            game.play("6 down;14 -")
        tap = textlog.Tap(game, swap)
        game.play("30 -;6 circle;160 -")
        for n in range(ids[0], ids[-1] + 1):
            if n > ids[0]:
                tap.seen.clear()
                game.play("6 rtrigger;100 -")
            strings = [raw.decode("cp932", "replace") for _, raw in tap.seen]
            shown = [s for s in strings if re.fullmatch(r"\d{3}", s)]
            if shown[-1:] != [f"{n:03}"]:
                raise RuntimeError(f"entry {n}: the game shows {shown}")
            drawn += strings
            if n in ids:
                shutil.copy(game.run.shot(f"{n}.png"), out / f"shots/TIP{n:03}.png")
                if n in pictures and swap is None:
                    game.play("6 triangle;200 -")
                    shutil.copy(game.run.shot(f"{n}.png"), out / f"shots/TIP{n:03}_zoom.png")
                    game.play("6 cross;100 -")
    finally:
        game.run.close()
        shutil.rmtree(run, ignore_errors=True)
    return drawn


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_en.iso")
    ap.add_argument("--out", type=Path, default=warp.ROOT / "work/qa/tips")
    ap.add_argument("--ids", type=numbers, default=list(range(1, COUNT + 1)))
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--blank", action="store_true", help="without the entry's text: what a picture covers")
    a = ap.parse_args()
    a.iso, a.out = a.iso.resolve(), a.out.resolve()
    (a.out / "shots").mkdir(parents=True, exist_ok=True)
    state = stages.path("tip", a.iso)
    start, failed, strings = time.time(), 0, set()
    with ThreadPoolExecutor(a.jobs) as pool:
        todo = [pool.submit(walk, a.iso, state, a.out, block, no_body if a.blank else None) for block in blocks(a.ids, 40)]
        for job in todo:
            try:
                strings.update(job.result())
            except Exception as error:
                failed += 1
                print("FAILED", error, flush=True)
    with (a.out / "strings.txt").open("w", encoding="utf-8", newline="\n") as f:
        f.writelines(s.replace("\n", "\\n") + "\n" for s in sorted(strings))
    shown = viewer.cover(a.out, strings)
    print(f"{len(a.ids)} entries, {failed} blocks failed, {shown} strings shown, {time.time() - start:.0f} s")
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
