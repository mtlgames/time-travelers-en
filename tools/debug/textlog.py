"""What the game really drew: every text object gets its string through 0x89a53b8 (text pointer in $a2), one call per text.
A breakpoint there lists the strings of any run, and can put another string in their place.

    python -X utf8 tools/debug/textlog.py EVENT|STATE.ppst ROUTE [--iso PATH] [--shot OUT.png]
        print the strings a route shows, with the frame each was set

From other tools: tap = Tap(game[, swap]); game.play(route); tap.seen = [(frame, bytes)], tap.cut =
the strings longer than their text object holds. swap(raw) returns the bytes to
draw instead, or None to leave the text alone."""
import argparse
import base64
from pathlib import Path
import re
import shutil
import struct
import sys

sys.path.append(str(Path(__file__).resolve().parent))
import warp  # noqa: E402

SETTEXT = 0x089A53B8
SCRATCH = 0x4000  # bytes below the stack pointer: free, the setter needs 0x460
CAPACITY = 0x9A  # of the text object ($a0): it draws one character less than this and drops the rest
MARKUP = re.compile(r"<[^>\n]*>|\[(?=[^\[\]/]*/[^\]]*\])|/[^\[\]/]*\]")


class Tap:
    def __init__(self, game, swap=None):
        self.game, self.swap, self.seen, self.cut, self.objects = game, swap, [], [], []
        game.run.ws.call("cpu.breakpoint.add", address=SETTEXT, enabled=True)
        game.run.run_to = self.run_to  # game.play() advances through this

    def run_to(self, frame):
        run, ws = self.game.run, self.game.run.ws
        target = run.base + round(frame * warp.psp.FRAME_US)
        while True:
            status = ws.call("cpu.status")
            if status["us"] >= target - 100:
                return
            if status["stepping"]:
                if status["pc"] == SETTEXT:
                    self.hit()
                ws.call("cpu.runUntilTime", us=target)
            run.wait_stop(target)

    def hit(self):
        ws = self.game.run.ws
        group = ws.call("cpu.getAllRegs")["categories"][0]
        regs = dict(zip(group["registerNames"], group["uintValues"]))
        text = regs["a2"]
        if not warp.RAM <= text < warp.RAM + warp.RAM_SIZE:
            return
        raw = ws.mem(text, min(2048, warp.RAM + warp.RAM_SIZE - text)).split(b"\0")[0]
        new = self.swap(raw) if self.swap else None
        if new is not None:
            place = (regs["sp"] - SCRATCH) & ~15
            ws.call("memory.write", address=place, base64=base64.b64encode(new + bytes(4)).decode())
            ws.call("cpu.setReg", name="a2", value=place)
            raw = new
        self.seen.append((self.game.frame, raw))
        self.objects.append(regs["a0"])
        room, = struct.unpack("<H", ws.mem(regs["a0"] + CAPACITY, 2))
        said = MARKUP.sub("", raw.decode("cp932", "replace"))
        if len(said) >= room:
            self.cut.append(f"{len(said)} characters, the text object holds {room - 1}: {said}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("start")
    ap.add_argument("route")
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_en.iso")
    ap.add_argument("--shot", type=Path)
    a = ap.parse_args()
    import film
    out = warp.ROOT / "work/qa/textlog"
    if a.start.endswith(".ppst"):
        game = film.preview.resume(a.iso.resolve(), out, Path(a.start).resolve())
    else:
        game = warp.Game(a.iso.resolve(), out)
        game.warp(a.start)
    try:
        tap = Tap(game)
        game.play(a.route)
        for frame, raw in tap.seen:
            print(frame, raw.decode("cp932", "replace"))
        if a.shot:
            shutil.copy(game.run.shot("final.png"), a.shot)
    finally:
        game.run.close()


if __name__ == "__main__":
    main()
