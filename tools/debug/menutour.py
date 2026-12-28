"""Shoot every screen that shows redrawn lettering outside the story: boot cards, title, menus, chapter lists, phone.

    python -X utf8 tools/debug/menutour.py [TOUR ..] [--iso PATH] [--out work/qa/menus] [--jobs 3]

TOURS: name: (stage of stages.py, "!event" of a cold boot, or "cold" for the power-on), [steps]. One shot after each step;
"60 x TIMES" waits that many frames that many times. OUT/shots/<tour>/<tour> <nnn>.png, a shot like the one before is left
out; sheets: OUT/sheets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import sys

from PIL import Image, ImageChops, ImageStat

sys.path.append(str(Path(__file__).resolve().parent))
import contact  # noqa: E402
import film  # noqa: E402
import stages  # noqa: E402
import warp  # noqa: E402

START = "3*{6 circle;300 -}"
MENU = START + ";6 start;200 -"
DOWN, RIGHT, OK, BACK = "6 down;40 -", "6 right;40 -", "6 circle;200 -", "6 cross;200 -"
COUNTED = "!clear;!poke 88a3b84=03e00008;!poke 88a3b88=24020001"
STORIES = {"kamiya": "C02A_1000", "fushimi": "H02A_0000", "mikoto": "P02A_0000", "ressenti": "R02A_0000",
           "shindo": "S02A_0000", "fukase": "I02A_0000", "last": "M07A_0000"}
TOURS = {
    "boot": ("cold", ["60 x 45"]),
    "title": ("-", ["10 -", DOWN, DOWN, DOWN, "6 up;40 -"]),
    # save slot, confirm, saved, a slot with data, the guide question; the prologue movie; then on into A01A_0030, whose
    # monitors show nothing when it is warped to
    "new_game": ("-", ["6 circle;240 -", "6 circle;60 -", "6 circle;60 -", "60 x 5", "6 circle;60 -", "60 x 3", "6 circle;60 -"]
                 + ["240 x 150"]
                 + ["6 circle;114 -"] * 90),
    "title_again": ("quit", ["10 -", "6 right;60 -", "6 left;60 -", "6 up;60 -", "6 circle;900 -", "10 -", DOWN, DOWN, "6 up;40 -",
                             "6 up;40 -", "6 circle;300 -", "6 circle;300 -", "6 circle;300 -"]),
    # the preview list opens after the true ending: every counter reads 1 (EBOOT 0x9FB84: jr ra; li v0, 1)
    "clear_menu": ("page", [f"{COUNTED};6 start;200 -"] + [DOWN] * 7),
    "avant": ("page", [f"{COUNTED};6 start;200 -;6 down;40 -", "6 right;60 -", "6 circle;300 -"] + [DOWN] * 8 + ["6 rtrigger;60 -"] * 3
              + [OK, "300 -", BACK]),
    "options": ("options", ["10 -"] + [s for _ in range(9) for s in (RIGHT, DOWN)] + [BACK]),
    "stops": ("stop_list", ["10 -", DOWN, "6 rtrigger;60 -", "6 square;60 -", "6 triangle;60 -", OK]),
    "tips_menu": ("tips_all", ["10 -", DOWN, "6 square;90 -", "6 triangle;90 -", "6 cross;200 -", DOWN, OK, OK, "6 rtrigger;90 -"]),
    "help": ("help_list", ["10 -", DOWN, OK, "6 right;90 -", "6 right;90 -", "6 left;90 -", BACK]),
    # the forced chart is empty and leaving it (Triangle, Cross) hangs the game: there is no play data to go back to
    "chart_view": ("chart", ["10 -", "6 start;200 -", "6 right;90 -", "6 right;90 -", "6 start;200 -", "6 up;60 -", "6 down;60 -"]),
    "choice_right": ("choice", ["10 -", "6 circle;120 -", "6 circle;60 -"] + ["60 x 20"]),
    "choice_wrong": ("time_stop", ["60 x 14", "6 circle;200 -", "6 square;150 -", "6 cross;150 -", "6 down;60 -", "6 circle;300 -",
                                   "60 x 8"]),
    "unlock": ("!P05A_2000a", [START] + ["6 circle;174 -"] * 34),
    # the choice that keeps Kuramoto's car off the detective: "TIME STOP lifted!" and guide 12
    "lifted": ("!C01A_1123_SEL_C01A_10", [START] + ["6 circle;114 -"] * 3 + ["6 circle;30 -"] + ["6 circle;39 -"] * 70),
    "guide": ("guide", ["6 circle;300 -"] + [OK] * 5),
    "phone_modes": ("modes", ["10 -", RIGHT, "6 left;40 -", OK]),
    "phone_birthday": ("birthday", ["10 -", "6 circle;60 -", "6 right;60 -", "6 circle;60 -", "6 circle;60 -", "6 circle;60 -",
                                    "6 cross;60 -"]),
    "phone_intro": ("intro", ["120 x 60"]),
    "phone_home": ("home", ["10 -", RIGHT, RIGHT, RIGHT, DOWN, RIGHT, RIGHT, "6 cross;60 -", "6 start;100 -", "6 select;100 -"]),
    "phone_mail": ("mail_list", ["10 -", "6 triangle;90 -", "6 square;90 -", OK, "6 start;90 -", BACK]),
    "phone_album": ("phone", ["6 right;40 -;6 right;40 -;6 circle;300 -", RIGHT, OK, "6 square;90 -", BACK]),
    "phone_skip": ("phone", ["6 right;40 -;6 right;40 -;6 right;40 -;6 circle;300 -", DOWN, OK, OK, BACK]),
    "phone_custom": ("phone", ["6 down;40 -;6 circle;300 -", DOWN, DOWN, DOWN, DOWN, "6 up;40 -", RIGHT, OK, DOWN, OK, BACK, BACK]),
    "phone_diary": ("diary", ["10 -", "6 circle;200 -", "6 circle;200 -", DOWN, OK, RIGHT, RIGHT, BACK, BACK]),
    "phone_net": ("net_list", ["10 -", DOWN, "6 square;90 -", "6 triangle;90 -", OK, OK, BACK]),
    "phone_password": ("phone", ["6 circle;300 -", RIGHT, "6 circle;60 -", "6 circle;60 -", "6 circle;60 -", BACK]),
    "phone_dress": ("dress", ["10 -", DOWN, RIGHT, OK, DOWN, OK, "6 triangle;90 -", "6 square;90 -", BACK]),
    "phone_call": ("call_choice", ["60 x 6", OK, "120 x 6", "6 start;90 -"]),
    "phone_last": ("phone", ["10 triangle;6 triangle+circle;10 triangle;120 -", "120 x 116"]),
}
# the Text Log (Up): scenes with long lines, names, links and speakers' colours
LOGS = {"kamiya": "C02A_1000", "fushimi": "H02A_0010", "mikoto": "P02A_0000", "ressenti": "R02A_0000", "shindo": "S02A_0010",
        "last": "M07A_0000", "fukase": "I02A_0010"}
for name, event in STORIES.items():
    if name != "fukase":  # an interlude: no menu
        TOURS[f"menu_{name}"] = (f"!{event}", [MENU] + [DOWN] * 5)
for name in ("kamiya", "mikoto", "last"):  # in these scenes Left opens it at once; boxview.py shows the text of all
    TOURS[f"recap_{name}"] = (f"!{STORIES[name]}", [START + ";6 left;300 -", "6 left;60 -", "6 left;60 -", "6 ltrigger;60 -",
                                            "6 rtrigger;60 -", "6 up;60 -", "6 down;60 -"])
for name, event in LOGS.items():
    TOURS[f"log_{name}"] = (f"!{event}", [START + ";20*{6 circle;114 -};6 up;200 -"] + ["3*{6 up;40 -}"] * 5
                            + ["6 ltrigger;90 -"] * 3)


def steps(plan):
    for step in plan:
        frames, times, count = step.partition(" x ")
        yield from ([f"{frames} -"] * int(count) if times else [step])


def tour(iso, out, name):
    place, plan = TOURS[name]
    folder, run = out / "shots" / name, out / "run" / name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    if place in stages.STAGES:
        game = film.preview.resume(iso, run, stages.path(place, iso))
    else:
        game = warp.Game(iso, run)
    last = None
    try:
        if place.startswith("!"):
            game.warp(place[1:])
        elif place == "-":
            game.warp("-")
        for i, step in enumerate(steps(plan)):
            stages.play(game, step)
            with Image.open(game.run.shot("final.png")) as shot:
                shot = shot.convert("RGB")
            if last is None or ImageChops.difference(shot, last).getbbox() and \
                    max(ImageStat.Stat(ImageChops.difference(shot, last)).mean) > 0.4:
                shot.save(folder / f"{name} {i:03}.png")
                last = shot
    finally:
        game.run.close()
        shutil.rmtree(run, ignore_errors=True)
    contact.sheets(folder, out / "sheets", name, None, cols=4, rows=5, zoom=1)
    return len(list(folder.glob("*.png")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tours", nargs="*", metavar="TOUR")
    ap.add_argument("--iso", type=Path, default=warp.ROOT / "build/time_travelers_en.iso")
    ap.add_argument("--out", type=Path, default=warp.ROOT / "work/qa/menus")
    ap.add_argument("--jobs", type=int, default=3)
    a = ap.parse_args()
    a.iso, a.out, failed = a.iso.resolve(), a.out.resolve(), 0

    def one(name):
        for _ in range(3):
            try:
                return tour(a.iso, a.out, name)
            except Exception as error:  # a dead or starved emulator
                note = f"{type(error).__name__}: {error}"
        return note

    todo = a.tours or list(TOURS)
    with ThreadPoolExecutor(a.jobs) as pool:
        for name, result in zip(todo, pool.map(one, todo)):
            print(name, result, flush=True)
            failed += isinstance(result, str)
    return int(failed > 0)


if __name__ == "__main__":
    sys.exit(main())
