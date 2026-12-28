"""Debug tool: land on any story event, menu or ending from a cold boot, or show any event string in the game's box.

    python -X utf8 tools/debug/warp.py regen tools/debug/scenes.tsv [--jobs 3] [--only NAME,..]
    python -X utf8 tools/debug/warp.py go EVENT [--route "3*{6 circle;200 -}"]
    python -X utf8 tools/debug/warp.py string EVENT:INDEX [EVENT:INDEX ..]    (ids: tools/debug/events.py EVENT)
    (all take --iso PATH; default rom/, outputs under work/states)

How it warps: at the title menu the RAM play data holds the event New Game starts (A01A_0000). Writing another event
name there and picking New Game starts that event.

scenes.tsv: name, event ("-" = stay on the title menu), route after the event starts ("-" = none), proof; tab separated.
Route: psp.py "FRAMES KEYS" steps joined with ";", plus N*{steps} to repeat. Proof, checked in RAM at the end:
"event" (the event's text table is loaded; string offsets are ignored, so it holds after translation),
"file:<path under work/extract>" (that disc file is loaded), "-" (screen only). A blank last frame also fails.
Each pass writes OUT/<name>.png and OUT/<name>.ppst; a miss writes neither and the run exits 1."""
import argparse
import base64
import re
import shutil
import struct
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
import cfgbin  # noqa: E402
import events  # noqa: E402
import psp  # noqa: E402

ISO = ROOT / "rom/Time Travelers.iso"
OUT = ROOT / "work/states"
RAM, RAM_SIZE = 0x08800000, 0x01800000
START_EVENT = b"A01A_0000"
# u32 1 then the 16-byte current-event name: the one copy New Game reads
NAME_SIGNATURE = rb"\x01\x00\x00\x00" + START_EVENT + rb"\x00{7}"
TITLE = "2550 -;6 circle;240 -"  # cold boot, close the data-install notice
# New Game > slot 1 > save yes > saved > beginner guide: no > the event's opening card
NEW_GAME = "4*{6 circle;300 -};6 down;30 -;6 circle;900 -"


SLOT_STRIDE, CLEARED = 0x43C, 0x1AC  # one slot record; its "TT Phone open" byte (EBOOT IsOpenTTPhone)


# (RAM address, instruction) in the running EBOOT:
# 1. "bnez v0" after strncmp(chapter, "M07"): else the chart's init closes it when no box was ever reached
# 2. "jal 0x8943524": the init lists every box, then this rebuilds the list from the reached ones only
CHART_PATCHES = [(0x0893728C, 0x14400005), (0x089386D0, 0x0E250D49)]


def expand(route):
    """N*{a;b} -> a;b;a;b... (no nesting)."""
    return re.sub(r"(\d+)\*\{([^}]*)\}", lambda m: ";".join([m[2]] * int(m[1])), route)


class Game:
    def __init__(self, iso, out):
        shutil.rmtree(out, ignore_errors=True)  # a fresh memstick each run
        self.run = psp.Run(psp.find_emu(None), str(iso), str(out))
        self.run.ws.s.settimeout(180)  # other agents' emulators share this machine: 30 s was not enough
        self.frame = 0

    def play(self, route):
        """Route steps, plus "!clear": mark save slot 1 as cleared (opens TT Phone and the mode select), and
        "!chart": let the time travel chart open (before pressing Start).
        Rotation QTEs take a D-pad circle: 5*{4 right;4 up;4 left;4 down}."""
        if not route or route == "-":
            return
        for step in expand(route).split(";"):
            if step.strip() == "!clear":
                self.write(self.play_data() + CLEARED, b"\x01")
                continue
            if step.strip() == "!chart":
                self.open_chart()
                continue
            for frames, keys in psp.parse_route(step):
                self.run.press(keys)
                end = self.frame + frames
                while self.frame < end:  # short hops: the debugger socket times out on a long one on a busy machine
                    self.frame = min(end, self.frame + 120)
                    self.run.run_to(self.frame)
        self.run.press([])

    def play_data(self):
        """RAM address of save slot 1's play data: the game's array of two slot records, found by its shape
        (pointer, stride, count 2), so it survives a moved .bss."""
        ram = self.ram()[:0x400000]
        words = struct.unpack(f"<{len(ram) // 4}I", ram)
        hits = sorted({words[i] for i in range(len(words) - 2)
                       if words[i + 2] & 0xFFFF == 2 and words[i + 1] & 0xFFFFFF == SLOT_STRIDE
                       and RAM <= words[i] < RAM + RAM_SIZE})
        if len(hits) != 1:
            raise RuntimeError(f"play data: {len(hits)} matches")
        return hits[0]

    def open_chart(self):
        """Show the whole time travel chart on a warped game: nop the two EBOOT instructions in CHART_PATCHES."""
        for addr, word in CHART_PATCHES:
            found = struct.unpack("<I", self.run.ws.mem(addr, 4))[0]
            if found not in (word, 0):
                raise RuntimeError(f"chart patch: {found:08x} at {addr:08x}, want {word:08x}")
            self.write(addr, bytes(4))

    def ram(self):
        return self.run.ws.mem(RAM, RAM_SIZE)

    def write(self, addr, data):
        self.run.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

    def warp(self, event, title=TITLE, new_game=NEW_GAME):
        """From a cold boot to the opening of EVENT ("-": the title menu)."""
        self.play(title)
        if event == "-":
            return
        self.set_event(event)
        self.play(new_game)

    def set_event(self, event):
        """At the title menu: the event New Game starts."""
        hits = [m.start() + 4 for m in re.finditer(NAME_SIGNATURE, self.ram())]
        if len(hits) != 1:
            raise RuntimeError(f"current-event buffer: {len(hits)} matches")
        self.name_at = RAM + hits[0]
        # the buffer holds "_SEL_" names too (21 characters, then zeros to at least 24)
        self.write(self.name_at, event.encode().ljust(24, b"\0"))

    def event(self):
        """The event that runs now (after a warp)."""
        return self.run.ws.mem(self.name_at, 24).split(b"\0")[0].decode("ascii", "replace")


def table_pattern(data):
    """A regex for one event's cfg.bin entry table in RAM, with the string offsets left open."""
    entries, so, _ = cfgbin.parse(data)
    pos, out = 16, b""
    for _, values in entries:
        n = data[pos + 4]
        head = ((pos + 5 + (n + 3) // 4 + 3) & ~3) - pos
        out += re.escape(data[pos:pos + head])
        pos += head
        for kind, _ in values:
            out += rb"[\s\S]{4}" if kind == 0 else re.escape(data[pos:pos + 4])
            pos += 4
    return out


def text_entries(data):
    """File positions of the string-offset values of the text entries, in entry order."""
    entries, so, _ = cfgbin.parse(data)
    pos, found = 16, []
    for key, values in entries:
        n = data[pos + 4]
        pos = (pos + 5 + (n + 3) // 4 + 3) & ~3
        for kind, v in values:
            if key == events.TEXT_KEY and kind == 0 and v >= 0:
                found.append(pos)
            pos += 4
    return found


def proven(game, event, proof):
    if proof == "-":
        return True
    if proof == "event":
        return re.search(table_pattern(events.events()[event]), game.ram()) is not None
    if proof.startswith("file:"):
        return (ROOT / "work/extract" / proof[5:]).read_bytes()[:4096] in game.ram()
    raise ValueError(f"unknown proof {proof!r}")


def scene(iso, out, name, event, route, proof):
    """One cold boot; returns None on a pass, else why it missed."""
    png, state, run_dir = out / f"{name}.png", out / f"{name}.ppst", out / "_run" / name
    png.unlink(missing_ok=True)
    state.unlink(missing_ok=True)
    game = None
    try:
        game = Game(iso, run_dir)
        game.warp(event)
        game.play(route)
        shot = game.run.shot("final.png")
        if psp.blank(shot):
            return f"{name}: blank screen ({shot})"
        if not proven(game, event, proof):
            return f"{name}: proof {proof} not in RAM ({shot})"
        game.run.save_state(str(state))
        shutil.copy(shot, png)
    except Exception as e:
        return f"{name}: {type(e).__name__}: {e} ({run_dir / 'ppsspp.log'})"
    finally:
        if game:
            game.run.close()


def read_scenes(path):
    rows = [line.split("\t") for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")]
    bad = [r for r in rows if len(r) != 4]
    if bad or len({r[0] for r in rows}) != len(rows):
        sys.exit(f"{path}: rows need 4 tab-separated columns and unique names; bad: {bad[:3]}")
    return rows


def regen(a):
    rows = read_scenes(a.scenes)
    if a.only:
        rows = [r for r in rows if r[0] in a.only.split(",")]
    events.events()  # load once, before the threads
    misses = []
    with ThreadPoolExecutor(a.jobs) as ex:
        futures = {ex.submit(scene, a.iso, a.out, *row): row[0] for row in rows}
        for n, future in enumerate(as_completed(futures), 1):
            miss = future.result()
            print(f"[{n}/{len(rows)}] {miss or futures[future] + ' ok'}", flush=True)
            misses += [miss] if miss else []
    print(f"{len(rows) - len(misses)}/{len(rows)} scenes reached")
    return 1 if misses or not rows else 0


def show_strings(a):
    """Each id: warp to its event, point every text entry at that string, and shoot the box."""
    failed = False
    for sid in a.ids:
        event, index = sid.rsplit(":", 1)
        data = events.events()[event]
        game = Game(a.iso, a.out / "_string" / f"{event}_{index}")
        try:
            game.warp(event)
            ram = game.ram()
            base = re.search(table_pattern(data), ram).start() - 16
            places = text_entries(data)
            offset = ram[base + places[int(index)]:base + places[int(index)] + 4]
            for place in places:
                game.write(RAM + base + place, offset)
            game.play("3*{6 circle;300 -}")  # past the opening card to a text box
            shot = a.out / f"{event}_{index}.png"
            shutil.copy(game.run.shot("final.png"), shot)
            _, so, _ = cfgbin.parse(data)
            text = cfgbin.string(ram[base:base + len(data) + 0x2000], so, struct.unpack("<i", offset)[0])
            print(f"{sid}\t{text.decode('cp932', 'replace')}\t{shot}")
        except Exception as e:
            failed = True
            print(f"{sid}: {type(e).__name__}: {e}")
        finally:
            game.run.close()
    return int(failed)


def go(a):
    miss = scene(a.iso, a.out, a.event, a.event, a.route, "event")
    print(miss or f"ok: {a.out / (a.event + '.png')} and .ppst")
    return int(bool(miss))


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--iso", type=Path, default=ISO)
    common.add_argument("--out", type=Path, default=OUT)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    p = sub.add_parser("regen", parents=[common])
    p.add_argument("scenes")
    p.add_argument("--jobs", type=int, default=3)
    p.add_argument("--only")
    p.set_defaults(fn=regen)
    p = sub.add_parser("go", parents=[common])
    p.add_argument("event")
    p.add_argument("--route", default="-")
    p.set_defaults(fn=go)
    p = sub.add_parser("string", parents=[common])
    p.add_argument("ids", nargs="+")
    p.set_defaults(fn=show_strings)
    a = ap.parse_args()
    a.out = a.out.resolve()
    sys.exit(a.fn(a))


if __name__ == "__main__":
    main()
