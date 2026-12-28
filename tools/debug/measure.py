"""Record several marker frames in one run. Use @scene to replay a scenes.tsv route."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import struct
import threading
import sys
sys.path.append(str(Path(__file__).resolve().parent))
import warp

WORK = warp.ROOT / "work/marker"
ISO = warp.ROOT / "build/time_travelers_marker.iso"
ROUTES = {a: c for a, b, c, d in warp.read_scenes(Path(__file__).with_name("scenes.tsv"))}


def await_ending(game):
    """Stop advancing as soon as the yellow Hint button appears. Circle would leave the screen."""
    from PIL import Image
    for _ in range(10):
        game.play("900 -")
        with Image.open(game.run.shot("button.png")) as frame:
            rgb = frame.convert("RGB")
            if all(r > 195 and 130 < g < 240 and b < 145
                   for r, g, b in (rgb.getpixel((x, 226)) for x in (170, 180, 300))):
                return
        game.play("6 circle;300 -")
    raise RuntimeError("Time Stop 1 did not show its Hint button")


def record(name, event, steps, save=False):
    out = WORK / "tour" / name
    out.mkdir(parents=True, exist_ok=True)
    if event.endswith(".ppst"):
        game = warp.Game.__new__(warp.Game)
        game.run = warp.psp.Run(warp.psp.find_emu(None), str(ISO), str(out / "resume"),
                                 state=str(Path(event).resolve()))
        game.run.ws.s.settimeout(180)
        game.frame = game.run.frame()
    else:
        game = warp.Game(ISO, out / "run")
    print(f"PPSSPP pid {game.run.p.pid}", flush=True)
    timer = threading.Timer(600, game.run.p.kill)
    timer.start()
    try:
        if event == "boot":
            game.play("2550 -")
        elif event.startswith(("!", "+")):
            if event.startswith("!"):
                # Use the special version of the chapter card (player caption).
                game.play(warp.TITLE)
                game.write(0x088FED08, struct.pack("<I", 0x24150001))
                game.warp(event[1:], title="-")
            else:
                game.warp(event[1:], new_game="4*{6 circle;300 -};36 -;6 circle;900 -")
        elif not event.endswith(".ppst"):
            game.warp(event)
        for i, route in enumerate(steps):
            if route in ("!notice", "!system"):
                # Enter the chart's own navigation warning state at the next update.
                # A warp has no selected box. Take the same null-selection path.
                game.write(0x0893D340, struct.pack("<I", 0x00001021))
                if route == "!system":
                    # Exercise the common notice window with the empty text-log message.
                    game.write(0x08AEDFDC, struct.pack("<I", 0x08ACFAA4))
                game.write(0x08AD19F8, struct.pack("<I", 0x0893D338) * 7)
                route = "100 -"
            if route.startswith("@"):
                route = ROUTES[route[1:]]
            if route == "!ending":
                await_ending(game)
            else:
                game.play(route)
            path = out / f"{i:02}.png"
            shutil.copyfile(game.run.shot("final.png"), path)
            print(f"{name} {i} frame {game.frame}", flush=True)
            if save:
                game.run.save_state(str(path.with_suffix(".ppst")))
        game.run.save_state(str(out / "end.ppst"))
        (out / "ram.bin").write_bytes(game.ram())
    finally:
        timer.cancel()
        game.run.close()


def tour():
    """One cold boot per independent route. Branch only from states of this exact image."""
    circle = "6 circle;300 -"
    jobs = [
        ("pcred", "P02A_0000", ["@ttp_cutscene", "12*{6 circle;600 -}", "5*{6 circle;600 -}",
                                "15*{6 circle;600 -};6 cross;600 -", "2*{6 right;80 -}", "6 circle;500 -"]),
        ("stop", "P01A_0010_SEL_P01A_00", ["3*{6 circle;300 -}", circle, "6 down;30 -;6 circle;500 -"]),
        ("abc", "P02A_0000", ["-"] + [circle]*7),
        ("tips_end", "P02A_0000", ["@tips_entry", "6 cross;200 -;6 down;50 -", "6 circle;200 -",
                                    "6 cross;180 -;6 cross;180 -"]),
        ("credits", "M07B_4100", ["@ending_staffroll"]),
        ("recap", "P02A_0000", ["@outline", "6 cross;160 -;6 start;180 -;5*{6 down;20 -};6 circle;200 -"]),
        ("list", "P02A_0000", ["@timestop_list"]),
        ("spec", "!C01A_0020", ["-"]),
        ("quiz", "R03Q_2120", ["@qte_select"]),
        ("help2", "P02A_0000", ["@help", "6 down;30 -;6 circle;240 -"]),
        ("tutorial_yes", "+P02A_0000", ["3*{6 circle;300 -}", "6 start;200 -;4*{6 down;20 -};6 circle;300 -"]),
        ("system", "P02A_0000", ["@time_chart", "!system"]),
        ("warn2", "system/00", ["!notice"]),
        ("voices", "abc/05", ["6 circle;55 -", "40 -", "40 -"]),
        ("mail2", "pcred/03", ["6 right;80 -;6 circle;250 -", "6 circle;250 -", "6 circle;180 -"]),
        ("diary2", "pcred/03", ["6 right;80 -;6 down;80 -;6 circle;250 -", "3*{6 circle;200 -}",
                                "6 cross;200 -"]),
        ("net2", "pcred/03", ["6 right;80 -;6 down;80 -;6 right;80 -;6 circle;250 -",
                              "6 circle;200 -", "6 circle;200 -"]),
        ("bad2", "stop/02", ["6 down;60 -", circle] + ["4*{6 circle;300 -}"]*5),
        ("bad3", "bad2/06", ["5*{6 circle;300 -}", "4*{6 circle;300 -}", "!ending"]),
        ("hint", "bad3/02", ["6 square;200 -"]),
    ]
    required = {warp.ROOT / line.split("\t")[3]
                for line in (warp.ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines()
                if line and not line.startswith("#")}
    required.update(WORK / f"tour/abc/{i:02}.png" for i in (3, 4, 5, 6))
    expected = {WORK / f"tour/{name}/{i:02}.png" for name, _, steps in jobs for i in range(len(steps))}
    if required - expected:
        raise ValueError(f"missing marker routes: {required - expected}")
    with ISO.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256")
    for path in (Path(__file__), Path(warp.__file__), Path(__file__).with_name("scenes.tsv")):
        digest.update(path.read_bytes())
    cache = WORK / "tour/verified.json"
    key = digest.hexdigest()

    def proof():
        result = {"build_and_routes": key}
        for path in required:
            if warp.psp.blank(str(path)):
                raise ValueError(f"blank measurement: {path}")
            result[path.relative_to(WORK).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        return result

    if cache.exists() and all(p.exists() for p in required):
        previous = json.loads(cache.read_bytes())
        if previous.get("build_and_routes") == key and previous == proof():
            print("Verified cached measurement shots against the same image and routes")
            return
    parents = {start.split("/")[0] for _, start, _ in jobs if "/" in start}
    with ThreadPoolExecutor(3) as pool:
        futures = {}

        def run(name, start, steps):
            if "/" in start:
                futures[start.split("/")[0]].result()
                start = str(WORK / "tour" / (start + ".ppst"))
            record(name, start, steps, save=name in parents)

        for job in jobs:
            futures[job[0]] = pool.submit(run, *job)
        for future in futures.values():
            future.result()
    cache.write_text(json.dumps(proof(), indent=2), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("start")
    parser.add_argument("steps", nargs="+")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    record(args.name, args.start, args.steps, args.save)
