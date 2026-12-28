"""Every movie of the disc, watched from start to end: sheets of frames and the sound track as WAV.

    python -X utf8 tools/debug/moviescan.py [--iso rom/...] [--out work/qa/movies] [--step 60] [MOVIE ..]

OUT/<movie>.wav (16 kHz mono, for a speech recogniser) and OUT/sheets/<movie>_<n>.png: a frame every --step frames (30 a
second), its time above it. OUT/movies.tsv: name, seconds, loudness of the track in dB. The movie comes from the ISO, the
sound out of its ATRAC3plus packets (an OMA header in front of the frames is all ffmpeg needs)."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[1]))
sys.path.append(str(Path(__file__).resolve().parent))
import contact  # noqa: E402
import cri  # noqa: E402
import movie  # noqa: E402
import pmf  # noqa: E402


def load(iso, name):
    with iso.open("rb") as f:
        entry = next(e for e in cri.read_tables(f)[3] if cri.filename(e).endswith(f"{name}.pmf"))
        f.seek(entry.off)
        return f.read(entry.csize)


def oma(packs):
    """The ATRAC3plus frames of a movie as an OMA file, or b"" for a silent one."""
    raw = b"".join(p[pay + 4:o + n] for p, items in packs for sid, o, n, pay in items if sid == 0xBD)
    if not raw:
        return b""
    out, at = [], 0
    head = bytearray(96)
    head[:8] = b"EA3\x01\x00\x60\xff\xff"
    head[32], head[34], head[35] = 1, raw[2], raw[3]
    while at + 8 < len(raw) and raw[at:at + 2] == b"\x0f\xd0":
        size = (((raw[at + 2] & 3) << 8 | raw[at + 3]) + 1) * 8
        out.append(raw[at + 8:at + 8 + size])
        at += 8 + size
    return bytes(head) + b"".join(out)


def scan(iso, out, name, step):
    data = load(iso, name)
    packs = pmf.packs(data)
    folder = out / "frames" / name
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "h264", "-i", "-", "-vf", f"select=not(mod(n\\,{step}))", "-fps_mode",
                    "passthrough", str(folder / "%05d.png")], input=pmf.video(packs), check=True)
    for i, path in enumerate(sorted(folder.glob("*.png"))):
        seconds = i * step / 30
        path.replace(folder / f"{name} {int(seconds) // 60:02}m{seconds % 60:04.1f}.png")
    contact.sheets(folder, out / "sheets", name, None, cols=5, rows=7, zoom=0.6)
    sound, level = oma(packs), "-"
    if sound:
        wav = out / f"{name}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "oma", "-i", "-", "-ac", "1", "-ar", "16000", str(wav)], input=sound,
                       check=True)
        log = subprocess.run(["ffmpeg", "-i", str(wav), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        level = re.search(r"mean_volume: (\S+)", log)[1]
    frames = sum(n for _, _, n in pmf.gops(packs))
    return f"{name}\t{frames / 29.97:.1f}\t{level}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--iso", type=Path, default=movie.DISC)
    ap.add_argument("--out", type=Path, default=movie.ROOT / "work/qa/movies")
    ap.add_argument("--step", type=int, default=60)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    names = a.names or sorted(movie.places())
    Image.init()
    with ThreadPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(lambda n: scan(a.iso, a.out, n, a.step), names))
    (a.out / "movies.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("\n".join(rows))


if __name__ == "__main__":
    main()
