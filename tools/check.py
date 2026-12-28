"""One-command check (the pre-commit hook runs it): every test file and the script check and lint (tools/batches.py), a few
jobs at a time; exit 1 on any failure.

Tests marked `slow` (emulator, full builds) are left out; run those with `python -m pytest -m slow`."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
NO_TESTS = 5  # pytest's exit code when every test in the file is marked slow
TESTS = {t.stem: PY + ["-m", "pytest", "-q", "-m", "not slow", str(t)] for t in sorted(ROOT.glob("tests/test_*.py"))}
JOBS = TESTS | {f"script {what}": PY + ["tools/batches.py", what] for what in ("check", "lint")}


def run(item):
    name, cmd = item
    p = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return name, p.returncode, (p.stdout + p.stderr).strip()


if __name__ == "__main__":
    if not TESTS:
        sys.exit("no tests found")
    failed = False
    with ThreadPoolExecutor(4) as ex:
        for name, code, out in ex.map(run, JOBS.items()):
            ok = code in (0, NO_TESTS)
            failed |= not ok
            print(f"== {name}: {'ok' if ok else f'FAIL ({code})'}\n{out}", flush=True)
    sys.exit(failed)
