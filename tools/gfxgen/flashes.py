"""Write gfx/flashes.tsv: the slanted riddle lines are set letter by letter (the generator cannot rotate)."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import gfx

OUT = ROOT / "gfx/flashes.tsv"
RIDDLE = "WHAT DID YOU LOSE?"
SIZE = 21
SHADES = ("ff0000", "f20808", "e01212")
rows = []


def row(path, image, rect, style, text):
    rows.append("\t".join((path, image, ",".join(map(str, rect)) if rect else "-", style, text)))


def comment(text):
    rows.append("# " + text)


comment("The skull's riddle and its five answers. Cells measured from the textures (the quads are stored at 1.25x or 0.5x)")
row("@red", "-", None, "font=sans-x size=23 min=18 fill=ff0000 glow=2:ff0000 clear=none", "-")
row("@word", "-", None, "font=sans-x size=46 min=30 fill=ffffff glow=3:ffffffb0 tracking=2 clear=none", "-")

# flat layout: three copies of the riddle and three of the answer
for path, word in (("sep/I02/psp/telop/i02a_0000_c3.xa", "WORK"), ("sep/I02/psp/telop/i02a_0030_c3.xa", "HOPE")):
    row(path, "002", (0, 0, 512, 256), "clear=alpha", "-")
    for shade, y in zip(SHADES, (0, 30, 206)):
        row(path, "002", (71, y, 263, 29), f"@red size=21 tracking=2 fill={shade} glow=1.5:{shade}", RIDDLE)
    for fill, box in zip(("ffffff", "f0f0f2", "e0e0e4"), ((7, 77, 153, 63), (7, 141, 153, 63), (167, 141, 153, 63))):
        row(path, "002", box, f"@word fill={fill}", word)

# slanted layout: the baseline drops 0.152 px for each px to the right
face = gfx.font("sans-x", SIZE)
style = {"fill": "ff0000", "glow": "2:ff0000"}
track = (236 - sum(face.getlength(c) for c in RIDDLE)) / (len(RIDDLE) - 1)
for path, word in (("sep/I02/psp/telop/i02a_0010_c2.xa", "TIME"), ("sep/I02/psp/telop/i02a_0020_c4.xa", "FREEDOM"),
                   ("sep/I02/psp/telop/i02a_0040_c2.xa", "FUTURE")):
    row(path, "001", (0, 0, 512, 256), "clear=alpha", "-")
    for line, shade in enumerate(SHADES):
        x = 10.0
        for letter in RIDDLE:
            wide = face.getlength(letter)
            if letter != " ":
                _, (w, h) = gfx.layer(letter, {"fill": shade, "glow": f"2:{shade}"}, "sans-x", SIZE, 999)
                centre = x + wide / 2
                top = round(64 * line + 17 + 0.152 * (centre - 14) - h / 2)
                box = (max(0, round(centre - w / 2)), max(64 * line, top), w, h)
                row(path, "001", box, f"@red size={SIZE} min={SIZE} fill={shade} glow=2:{shade}", letter)
            x += wide + track
    for k, fill in enumerate(("ffffff", "f0f0f2", "e0e0e4")):
        row(path, "001", (264, 48 * k + 2, 92, 46), f"@word size=28 min=18 tracking=0 fill={fill}", word)

comment("Countdown strip: the riddle and the cage line; the digits stay")
strip = "sep/C03/psp/telop/c03a_3000_c5.xa"
row(strip, "002", (0, 0, 400, 192), "clear=alpha", "-")
for k, shade in enumerate(("ff0000", "e80404", "d00808")):
    row(strip, "002", (22, 32 * k, 314, 32), f"@red size=23 tracking=2 fill={shade} glow=2:{shade}", RIDDLE)
    row(strip, "002", (5, 96 + 32 * k, 349, 32), f"@red size=23 tracking=1.5 fill={shade} glow=2:{shade}",
        "YOU ARE BIRDS IN A CAGE")

comment("Monitor screens of the effect files")
power = "sep/M07/psp/effect/event/st07/ef_M07A_5000/ef_M07A_5000_c00300/ef_M07A_5000_c00300.xc"
row("@screen", "-", None, "font=sans-b size=28 min=18 fill=ffffff glow=3:ffffffa0", "-")
row(power, "002", (2, 2, 252, 60), "@screen", "ALL SYSTEMS NORMAL")
row(power, "001", (2, 2, 252, 60), "@screen", "TEST RUN IN PROGRESS")
alarm = "sep/A01/psp/effect/event/st01/ef_A01A_0030/ef_A01A_0030_c05100/ef_A01A_0030_c05100.xc"
row(alarm, "008", (0, 33, 64, 31), "clear=alpha", "-")
row(alarm, "008", (0, 33, 64, 9), "font=xcond-b size=8 min=6 fill=ffffff", "EVACUATION NOTICE")
for y, text in ((43, "A serious accident may have occurred."), (50, "Follow the emergency commander's"),
                (57, "orders and evacuate at once.")):
    row(alarm, "008", (0, y, 64, 6), "font=xcond-s size=5 min=3 fill=ffffff", text)

with open(OUT, "w", encoding="utf-8", newline="\n") as out:
    out.write("\n".join(rows) + "\n")
print(len(rows), "rows")
