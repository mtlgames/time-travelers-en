"""Show any text in the game's own message box: python -X utf8 tools/debug/preview.py TEXTS.txt [--iso PATH] [--jobs 6]
[--shots 8] [--every 30]

TEXTS.txt has one raw game string per line (markup and \\n as stored in the script). ＊ lines use a narration box, the
rest a voiced line, both in P02A_0000 with every text entry of the event pointed at the string. Frames go to
work/qa/preview/<line>/f<frames after the press>.png. The ISO must hold the ASCII fonts (default: the marker disc).
The starting state is made once per ISO by one cold boot, then every string starts from it."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import shutil
import struct
import sys

sys.path.append(str(Path(__file__).resolve().parent))
import warp

EVENT = "P02A_0000"
# Circle presses from the event's start to just before a narration page and to just before a voiced line.
BEFORE = {"narration": "3*{6 circle;300 -}", "voice": "5*{6 circle;300 -}"}
TARGET = {"narration": 2, "voice": 4}


def resume(iso, out, state):
    game = warp.Game.__new__(warp.Game)
    game.run = warp.psp.Run(warp.psp.find_emu(None), str(iso), str(out), state=str(state))
    game.run.ws.s.settimeout(180)
    game.frame = game.run.frame()
    return game


def start(iso, out):
    """A state at the event's opening card, regenerated when the ISO changes. The game copies each string when its
    box opens, so the text has to be in place before the presses that lead there."""
    stat = iso.stat()
    folder = out.parent / "preview_states" / f"{iso.stem}_{stat.st_size}_{stat.st_mtime_ns}"
    path = folder / "start.ppst"
    if not path.exists():
        folder.mkdir(parents=True, exist_ok=True)
        game = warp.Game(iso, folder / "run")
        try:
            game.warp(EVENT)
            game.run.save_state(str(path))
        finally:
            game.run.close()
    return path


def show(iso, out, text, state, shots, every):
    data = warp.events.events()[EVENT]
    # Only the target entry gets the text. The others share a fixed short page, so the presses stay in step.
    target = TARGET["narration" if text.startswith("＊") else "voice"]
    filler = "＊...".encode("cp932") + b"\0"
    raw = filler + text.encode("cp932") + b"\0"
    game = resume(iso, out / "run", state)
    try:
        ram = game.ram()
        base = re.search(warp.table_pattern(data), ram).start() - 16
        # The build replaces the strings, so read the pool's place and size from the copy in RAM.
        start, length = struct.unpack_from("<2I", ram, base + 4)
        if len(raw) > length:
            raise ValueError(f"{len(raw)} bytes, the pool holds {length}")
        game.write(warp.RAM + base + start, raw)
        for i, place in enumerate(warp.text_entries(data)):
            game.write(warp.RAM + base + place, struct.pack("<I", len(filler) if i == target else 0))
        game.play(BEFORE["narration" if text.startswith("＊") else "voice"] + ";6 circle")
        for i in range(1, shots + 1):
            game.play(f"{every} -")
            shutil.copy(game.run.shot("final.png"), out / f"f{i * every:04}.png")
    finally:
        game.run.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("texts", type=Path)
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_marker.iso")
    ap.add_argument("--out", type=Path, default=warp.ROOT / "work/qa/preview")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--shots", type=int, default=8)
    ap.add_argument("--every", type=int, default=30)
    a = ap.parse_args()
    a.iso, a.out = a.iso.resolve(), a.out.resolve()
    warp.events.events()
    lines = [t for t in a.texts.read_text(encoding="utf-8").splitlines() if t]
    state = start(a.iso, a.out)
    shutil.rmtree(a.out, ignore_errors=True)
    jobs = []
    with ThreadPoolExecutor(a.jobs) as pool:
        for i, text in enumerate(lines, 1):
            out = a.out / f"{i:02}"
            out.mkdir(parents=True)
            jobs.append((out, text, pool.submit(show, a.iso, out, text, state, a.shots, a.every)))
    failed = 0
    for out, text, job in jobs:
        failed += job.exception() is not None
        print(f"{out}\t{job.exception() or 'ok'}\t{text}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
