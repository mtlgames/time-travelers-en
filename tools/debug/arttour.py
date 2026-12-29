"""Play every event that shows a redrawn picture (gfx.edits) and shoot it once a second, for the visual review.

    python -X utf8 tools/debug/arttour.py [EVENT ..] [--iso PATH] [--out work/qa/art] [--jobs 3] [--shots 90]
    python -X utf8 tools/debug/arttour.py --list          the events and the pictures each of them loads

An event's script (.stb) names the pictures it loads. From a cold boot: warp to the event, Circle every third second.
OUT/shots/<event>/<event> <nnn>.png; a shot that looks like the one before is left out. Sheets: OUT/sheets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import functools
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageChops, ImageStat

sys.path.append(str(Path(__file__).resolve().parent))
import contact  # noqa: E402
import events  # noqa: E402
import warp  # noqa: E402

sys.path.append(str(warp.ROOT / "tools"))

STEP = ("6 circle;54 -", "60 -", "60 -")
LONG = {"S02A_0010": 200}  # events whose picture comes later than --shots
MORE = ("R04A_2130", "R04B_2130")  # scripts that no event table names; the second shows the redrawn shirt
# the command banners qte_telop01-18, in this order; they show in the first seconds
BANNERS = {event: 14 for event in (
    "P01Q_1000a", "C01Q_2100", "P01Q_3110a", "P02Q_0210", "R02Q_3200", "H02Q_3120", "H02Q_3330", "C02Q_3000", "H03Q_1130",
    "R03Q_2120", "S03Q_3000", "P03Q_3020", "H04Q_0010", "P04Q_0010", "S04Q_1000", "P04Q_3000", "R05Q_1100", "R05Q_3010")}


@functools.cache
def pictures():
    """{event: [picture]} for the pictures of the event archives (menus have boxview.py and the scene list)."""
    import gfx
    names = sorted({Path(p).stem for p in gfx.edits() if p.startswith("sep/") and "/TTP/" not in p})
    known, out = events.events(), {}
    for script in sorted((warp.ROOT / "work/extract/sep").rglob("*.stb")):
        data = script.read_bytes().lower()
        used = [n for n in names if n.lower().encode() in data]
        if used and script.stem in known:
            out.setdefault(script.stem, []).extend(used)
    lost = set(names) - {n for used in out.values() for n in used}
    if lost:
        print("in no event script:", ", ".join(sorted(lost)))
    return out


def tour(iso, out, event, count):
    folder = out / "shots" / event
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    game = warp.Game(iso, out / "run" / event)
    last = None
    try:
        game.warp(event)
        for i in range(count):
            game.play(STEP[i % len(STEP)])
            with Image.open(game.run.shot("final.png")) as shot:
                shot = shot.convert("RGB")
            if max(ImageStat.Stat(shot).stddev) < 2:
                continue  # one flat colour
            if last is None or max(ImageStat.Stat(ImageChops.difference(shot, last)).mean) > 2.5:
                shot.save(folder / f"{event} {i:03}.png")
                last = shot
    finally:
        game.run.close()
        shutil.rmtree(out / "run" / event, ignore_errors=True)
    contact.sheets(folder, out / "sheets", event, None, cols=4, rows=6, zoom=0.9)
    return len(list(folder.glob("*.png")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("events", nargs="*")
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_en.iso")
    ap.add_argument("--out", type=Path, default=warp.ROOT / "work/qa/art")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--shots", type=int, default=90)
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        for event, used in pictures().items():
            print(event, *used)
        return 0
    a.iso, a.out, failed = a.iso.resolve(), a.out.resolve(), 0

    def one(event):
        for attempt in range(3):
            try:
                return tour(a.iso, a.out, event, LONG.get(event) or BANNERS.get(event) or a.shots)
            except Exception as error:  # a dead or starved emulator
                note = f"{type(error).__name__}: {error}"
        return note

    todo = a.events or sorted({*pictures(), *BANNERS, *MORE})
    with ThreadPoolExecutor(a.jobs) as pool:
        for event, result in zip(todo, pool.map(one, todo)):
            print(event, result, flush=True)
            failed += isinstance(result, str)
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
