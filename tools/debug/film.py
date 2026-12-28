"""Shoot a scene at a steady pace, to see when each line opens, how fast it types and when it goes:

    python -X utf8 tools/debug/film.py EVENT [EVENT ..] [--iso PATH] [--shots 40] [--every 20] [--keys "6 circle"]

One cold boot and warp per event (side by side, --jobs 3), then a shot every --every frames: work/qa/film/<event>/f<n>.png
and a contact sheet sheet.png of the text area. --keys are pressed once, before the first shot. The state at the event's
opening is kept (start.ppst) and used again while the ISO is the same."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.append(str(Path(__file__).resolve().parent))
import preview  # noqa: E402
import warp  # noqa: E402


def stamp(iso):
    stat = iso.stat()
    return f"{iso.stem}_{stat.st_size}_{stat.st_mtime_ns}"


def film(iso, out, event, keys, shots, every, crop):
    folder = out / event
    state = folder / f"start_{stamp(iso)}.ppst"
    for old in folder.glob("f*.png"):
        old.unlink()
    folder.mkdir(parents=True, exist_ok=True)
    if state.exists():
        game = preview.resume(iso, folder / "run", state)
    else:
        for old in folder.glob("start_*.ppst"):
            old.unlink()
        game = warp.Game(iso, folder / "run")
        game.warp(event)
        game.run.save_state(str(state))
    try:
        if keys:
            game.play(keys)
        for i in range(shots):
            game.play(f"{every} -")
            shutil.copy(game.run.shot("final.png"), folder / f"f{i * every:05}.png")
    finally:
        game.run.close()
    subprocess.run([sys.executable, "-X", "utf8", str(Path(warp.SCRIPTS) / "sheet.py"), str(folder), "--crop", crop, "--cols", "3",
                    "--max", "60", "--out", str(folder / "sheet.png")], check=True, stdout=subprocess.DEVNULL)
    return folder / "sheet.png"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("events", nargs="+")
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_en.iso")
    ap.add_argument("--out", type=Path, default=warp.ROOT / "work/qa/film")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--shots", type=int, default=40)
    ap.add_argument("--every", type=int, default=20)
    ap.add_argument("--keys", default="")
    ap.add_argument("--crop", default="0,150,480,122")
    a = ap.parse_args()
    a.iso, a.out = a.iso.resolve(), a.out.resolve()
    warp.events.events()
    with ThreadPoolExecutor(a.jobs) as pool:
        for sheet in pool.map(lambda e: film(a.iso, a.out, e, a.keys, a.shots, a.every, a.crop), a.events):
            print(sheet, flush=True)


if __name__ == "__main__":
    main()
