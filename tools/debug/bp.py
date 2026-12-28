"""Which of these code addresses run, in order, with their arguments.

    python -X utf8 tools/debug/bp.py EVENT|STATE.ppst ROUTE ADDR.. [--hits 40] [--shot NAME.png]

Plays ROUTE (a warp.py route) after the warp or loaded state with breakpoints on the ADDRs (hex)."""
import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import warp  # noqa: E402

REGS = ("pc", "ra", "a0", "a1", "v0", "s0", "s1")


def open_game(start, out):
    if not start.endswith(".ppst"):
        game = warp.Game(warp.ISO, out)
        game.warp(start)
        return game
    game = warp.Game.__new__(warp.Game)
    game.run = warp.psp.Run(warp.psp.find_emu(None), str(warp.ISO), str(out), state=str(Path(start).resolve()))
    game.run.ws.s.settimeout(180)
    game.frame = 0
    return game


def regs(ws):
    r = ws.call("cpu.getAllRegs")["categories"][0]
    values = dict(zip(r["registerNames"], r["uintValues"]))
    return {n: values[n] for n in REGS if n in values}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("start")
    ap.add_argument("route")
    ap.add_argument("addr", nargs="+")
    ap.add_argument("--hits", type=int, default=40)
    ap.add_argument("--read", action="append", default=[], help="also stop on reads of this 4-byte address (hex)")
    ap.add_argument("--shot", default="bp.png")
    ap.add_argument("--write", action="append", default=[], help="also stop on writes of this 4-byte address (hex)")
    a = ap.parse_args()
    game = open_game(a.start, warp.OUT / "_bp")
    run, ws = game.run, game.run.ws
    seen = 0
    try:
        for addr in a.addr:
            ws.call("cpu.breakpoint.add", address=int(addr, 16), enabled=True)
        for addr in a.read:  # ADDR or ADDR:SIZE (hex)
            base, _, size = addr.partition(":")
            ws.call("memory.breakpoint.add", address=int(base, 16), size=int(size or "4", 16), enabled=True,
                    read=True, write=False)
        for addr in a.write:
            ws.call("memory.breakpoint.add", address=int(addr, 16), size=4, enabled=True, read=False, write=True)
        for step in warp.expand(a.route).split(";"):
            for frames, keys in warp.psp.parse_route(step):
                run.press(keys)
                game.frame += frames
                target = run.base + round(game.frame * warp.psp.FRAME_US)
                while True:
                    status = ws.call("cpu.status")
                    if status["us"] >= target - 100:
                        break
                    if status["stepping"]:
                        ws.call("cpu.runUntilTime", us=target)
                    run.wait_stop(target)
                    status = ws.call("cpu.status")
                    if status["us"] < target - 100:  # stopped short: a breakpoint
                        r = regs(ws)
                        print(f"frame {run.frame()}", " ".join(f"{k}={v:08x}" for k, v in r.items()), flush=True)
                        seen += 1
                        if seen >= a.hits:
                            return
        print(f"{seen} hits")
    finally:
        print("shot:", run.shot(a.shot))
        run.close()


if __name__ == "__main__":
    main()
