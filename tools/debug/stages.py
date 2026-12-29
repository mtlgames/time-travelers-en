"""Named states of one disc, each made from its parent, so a long route is played once per build.

    python -X utf8 tools/debug/stages.py [NAME ..] [--iso PATH] [--jobs 3]     make them (all by default)
    python -X utf8 tools/debug/stages.py NAME --log "ROUTE" "ROUTE" ..         play each route from one stage, list the
                                                                               strings drawn, shots in stages/log.png

STAGES: name: (event or parent stage, route). States and shots: work/qa/stages/<disc stamp>/<name>.ppst/.png; states of
older builds of the same disc are deleted. path(name, iso) makes what is missing. Route extras are those of warp.py, plus "!lua NAME=VALUE"
(true, false or a number): set a Lua variable of the running game."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import re
import shutil
import struct
import subprocess
import sys
import threading
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import film  # noqa: E402
import luaram  # noqa: E402
import textlog  # noqa: E402
import warp  # noqa: E402

OUT = warp.ROOT / "work/qa/stages"
PHONE = ";".join(["6 circle;600 -"] * 6)
STAGES = {
    "page": ("P02A_0000", "3*{6 circle;300 -}"),
    "menu": ("page", "6 start;200 -"),
    "stop_list": ("menu", "6 down;20 -;6 circle;300 -"),
    "tips_list": ("menu", "2*{6 down;20 -};6 circle;300 -"),
    "tips_all": ("page", "!tips;6 start;200 -;2*{6 down;20 -};6 circle;300 -"),
    "tip": ("tips_all", "6 circle;300 -"),
    "options": ("menu", "3*{6 down;20 -};6 circle;300 -"),
    "help_list": ("menu", "4*{6 down;20 -};6 circle;300 -"),
    "quit": ("menu", "5*{6 down;20 -};6 circle;300 -"),
    "outline": ("page", "6 left;300 -"),
    # scenes.tsv ttp_home, in pieces: cleared game > mode select > birthday > intro > choice > call > phone home
    "modes": ("menu", "5*{6 down;20 -};6 circle;200 -;!clear;6 up;30 -;6 circle;900 -;3*{6 circle;600 -};6 circle;900 -"),
    "birthday": ("modes", "6 right;90 -;6 circle;600 -"),
    "intro": ("birthday", "6 circle;90 -;6 right;90 -;6 circle;90 -;6 left;90 -;6 circle;90 -;6 right;90 -;6 circle;90 -;"
                          "6 circle;600 -;6 up;90 -;6 circle;900 -"),
    "answers": ("intro", "20*{6 circle;600 -};6 circle;600 -;6*{6 circle;600 -}"),
    "home": ("answers", "48*{6 circle;600 -};6 cross;600 -"),
    # the phone's own debug switches: every icon, mail, TIPS entry and diary page is there
    "phone": ("home", "!lua _TTP_DEBUG=true;!lua _TTP_DEBUG_SELECT=true;!lua dbgMail=1;!lua dbgTips=1;!lua dbgDiary=1;10 -"),
    # its debug menu (Start): R + left/right the kind of call, left/right the call, 3 down + right "pick up = true"
    "phone_menu": ("phone", "!lua textShow=true;6 start;30 -"),
    "call": ("phone_menu", "4*{6 rtrigger+right;14 rtrigger};3*{6 down;10 -};6 right;20 -;6 circle;30 -;"
                           "!lua _TTP_DEBUG=false;!before 3 3000"),  # the phone rings for a random time
    "call_choice": ("call", "1084 -"),  # up to 120 frames before two answers
    "mail_list": ("phone", "6 right;40 -;6 circle;200 -"),
    "mail": ("mail_list", "6 circle;200 -"),
    "diary": ("phone", "6 down;40 -;6 right;40 -;6 circle;200 -"),
    "net_list": ("phone", "6 down;40 -;2*{6 right;40 -};6 circle;200 -"),
    "net": ("net_list", "6 circle;200 -"),
    "net_page": ("net", "6 circle;200 -"),
    "diary_list": ("diary", "2*{6 circle;200 -}"),
    # boxes of the story part, just before they open
    "card": ("-", "!event P02A_0000;4*{6 circle;300 -};6 down;30 -;6 circle;680 -"),
    # the card of the last chapter: its caption is a character's name (the branch at 0x88fed08 decides)
    "special_card": ("-", "!poke 88fed08=24150001;!event C01A_0020;4*{6 circle;300 -};6 down;30 -;6 circle;680 -"),
    "choice": ("P01A_0010_SEL_P01A_00", "4*{6 circle;300 -}"),
    "qte": ("R03Q_2120", "2*{6 circle;300 -}"),
    "time_stop": ("choice", "6 down;30 -;6 circle;500 -;6 down;60 -;30*{6 circle;300 -};900 -;2*{6 circle;300 -;900 -};"
                            "6 circle;300 -;400 -"),
    "help_row": ("help_list", "6 down;40 -"),
    "menu_help": ("menu", "4*{6 down;20 -}"),
    "chart": ("page", "!chart;6 start;200 -;6 circle;900 -"),
    # the phone's debug keys: Square + Circle opens the dress-up screen, Triangle + Circle the last scene and its credits
    "dress": ("phone", "10 square;6 square+circle;10 square;300 -"),
    "phone_roll": ("phone", "10 triangle;6 triangle+circle;10 triangle;13700 -"),
    "roll": ("M07B_4100", "3*{6 circle;300 -};24*{6 circle;150 -}"),
    "time_lock": ("C05A_2080e", "25*{6 circle;174 -};100 -"),  # just before the notice with guide 29 opens
    "guide": ("-","!event P02A_0000;4*{6 circle;300 -};36 -;6 circle;900 -;3*{6 circle;300 -};6 start;200 -;4*{6 down;20 -}"),
}
LOCKS, FOLDER = {name: threading.Lock() for name in STAGES}, threading.Lock()


SHOWN = {"!tips": (0x1CD, 447)}  # play data: a "times shown" byte per TIP, from TIP 0; then one per help page (+0x3CC)


def play(game, route):
    """warp.Game.play with "!lua" and "!tips" steps."""
    for step in re.findall(r"![a-z]+[^;]*|[^!]+", route):
        step = step.strip(";")
        if step.startswith("!lua "):
            name, _, value = step[5:].partition("=")
            value = value == "true" if value in ("true", "false") else float(value)
            if not luaram.put(game, name, value):
                raise RuntimeError(f"no Lua variable {name}")
        elif step.startswith("!event "):  # at the title menu: the event New Game starts
            game.set_event(step[7:])
        elif step.startswith("!poke "):  # "!poke 88fed08=24150001": a 32-bit word in RAM, both in hex
            address, _, word = step[6:].partition("=")
            game.write(int(address, 16), struct.pack("<I", int(word, 16)))
        elif step.startswith("!stick "):  # "!stick down 60": hold the analog stick for 60 frames
            _, way, frames = step.split()
            y = {"up": 1, "down": -1}[way]
            game.run.ws.call("input.analog.send", x=0, y=y, stick="left")
            game.play(f"{frames} -")
            game.run.ws.call("input.analog.send", x=0, y=0, stick="left")
        elif step.startswith("!before "):  # "!before 3 3000": 4 frames before a text of 3 rows is set, at most 3000 frames on
            rows, limit = map(int, step[8:].split())
            mark = OUT / f"before_{id(game)}.ppst"
            game.run.save_state(str(mark))
            reload(game, mark)
            tap = textlog.Tap(game)
            start = 0
            for width in (60, 1):  # the minute, then the frame
                while not any(raw.count(b"\n") == rows - 1 for _, raw in tap.seen):
                    if game.frame > limit:
                        raise RuntimeError(f"no text of {rows} rows within {limit} frames")
                    start = game.frame
                    game.play(f"{width} -")
                reload(game, mark)
                game.play(f"{start if width > 1 else start - 4} -")
                tap.seen.clear()
            mark.unlink()
        elif step in SHOWN:
            at, size = SHOWN[step]
            game.write(game.play_data() + at, bytes([1]) * size)
        elif step:
            game.play(step)


def reload(game, state):
    run = game.run
    run.ws.call("game.state.load", path=str(state), wait=True)
    run.base = run.ws.call("cpu.status")["us"]
    run.keys = None
    game.frame = 0


def folder(iso):
    place = OUT / film.stamp(iso)
    with FOLDER:
        if not place.exists():
            if OUT.exists():
                for old in OUT.glob(f"{iso.stem}_[0-9]*"):  # older builds of this same disc
                    shutil.rmtree(old, ignore_errors=True)  # an open file stays for the next time
            place.mkdir(parents=True)
    return place


def path(name, iso):
    place = folder(iso) / f"{name}.ppst"
    with LOCKS[name]:
        if place.exists():
            return place
        parent, route = STAGES[name]
        run = place.with_name(f"run_{name}")
        if parent in STAGES:
            game = film.preview.resume(iso, run, path(parent, iso))
        else:
            game = warp.Game(iso, run)
            game.warp(parent)
        try:
            play(game, route)
            shutil.copy(game.run.shot("final.png"), place.with_suffix(".png"))
            game.run.save_state(str(place))
        finally:
            game.run.close()
            shutil.rmtree(run, ignore_errors=True)
    return place


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", metavar="NAME")
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_en.iso")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--log", metavar="ROUTE", nargs="+")
    a = ap.parse_args()
    a.iso = a.iso.resolve()
    folder(a.iso)
    if a.log:
        state = path(a.names[0], a.iso)
        game = film.preview.resume(a.iso, OUT / f"log_{a.names[0]}", state)
        shots = []
        try:
            tap = textlog.Tap(game)
            for i, route in enumerate(a.log):
                reload(game, state)
                tap.seen.clear()
                play(game, route)
                print(f"== {i}: {route}")
                first = {}
                for hit, (frame, raw) in enumerate(tap.seen):
                    first.setdefault(raw, []).append((hit, frame))
                for raw, at in first.items():  # number of the first hit, its frame, how often, text
                    print(f"{at[0][0]:4} {at[0][1]:5} x{len(at):<4}", raw.decode("cp932", "replace")[:150].replace("\n", "|"))
                shots.append(OUT / f"log_{i:02}.png")
                shutil.copy(game.run.shot("final.png"), shots[-1])
        finally:
            game.run.close()
        subprocess.run([sys.executable, "-X", "utf8", str(Path(warp.SCRIPTS) / "sheet.py"), *map(str, shots), "--cols", "3",
                        "--div", "1", "--out", str(OUT / "log.png")], check=True, stdout=subprocess.DEVNULL)
        return
    with ThreadPoolExecutor(a.jobs) as pool:
        for place in pool.map(lambda n: path(n, a.iso), a.names or STAGES):
            print(place.name, flush=True)


if __name__ == "__main__":
    main()
