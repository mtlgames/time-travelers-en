"""Play on from an event or a savestate, leaving a shot (and a state) after every step, so a hang loses nothing.

    python -X utf8 tools/debug/trail.py NAME EVENT|STATE.ppst STEP.. [--repeat N]

STEP is a warp.py route ("5*{6 circle;200 -}", "!clear"). Output: work/states/_trail/NAME/NNN.png, NNN.ppst and
ram.bin (user RAM after the last step, for mipsre.py)."""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import warp  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("start")
    ap.add_argument("steps", nargs="+")
    ap.add_argument("--repeat", type=int, default=1)
    a = ap.parse_args()
    out = warp.OUT / "_trail" / a.name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    if a.start.endswith(".ppst"):
        game = warp.Game.__new__(warp.Game)
        game.run = warp.psp.Run(warp.psp.find_emu(None), str(warp.ISO), str(out / "run"),
                                state=str(Path(a.start).resolve()))
        game.run.ws.s.settimeout(180)
        game.frame = game.run.frame()
    else:
        game = warp.Game(warp.ISO, out / "run")
    try:
        if not a.start.endswith(".ppst"):
            game.warp(a.start)
        for i, step in enumerate(a.steps * a.repeat):
            game.play(step)
            shutil.copy(game.run.shot("final.png"), out / f"{i:03d}.png")
            game.run.save_state(str(out / f"{i:03d}.ppst"))
            print(i, flush=True)
        (out / "ram.bin").write_bytes(game.ram())
    finally:
        game.run.close()


if __name__ == "__main__":
    main()
