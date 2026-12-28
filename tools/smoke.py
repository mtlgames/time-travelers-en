"""Cold-boot the image to the title menu: python -X utf8 tools/smoke.py [ISO]

Without an argument it boots build/time_travelers_en.iso, or the original disc while no build exists yet, and says which.
Exit 0 only when emu.py --smoke passes. The last shot is work/qa/smoke/final.png."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build/time_travelers_en.iso"
ORIGINAL = ROOT / "rom/Time Travelers.iso"

if __name__ == "__main__":
    iso = Path(sys.argv[1]) if sys.argv[1:] else BUILD if BUILD.exists() else ORIGINAL
    print(f"smoke: {iso}", flush=True)
    sys.exit(subprocess.run(
        [sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", str(iso), "--out", "work/qa/smoke",
         "--route", "tools/routes/boot.txt", "--smoke"], cwd=ROOT, stdin=subprocess.DEVNULL).returncode)
