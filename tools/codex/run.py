"""codex for the review scripts: without the MCP servers of the user's settings, and with a time limit.

Put this folder first on PATH, then run vqa.py or review_agent.py as usual (codex.cmd here is found before the real one):

    PATH="$PWD/tools/codex:$PATH" python -X utf8 tools/skill.py vqa.py codex work/qa/chunks_*/*.txt ...

Each call of the real codex would start every MCP server and can wait for ever on a child that keeps the pipe open. Here
the output goes to a file, and after CODEX_LIMIT seconds (default 600) the call's own process tree is stopped."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

HERE = Path(__file__).resolve().parent


def real():
    path = os.pathsep.join(p for p in os.environ["PATH"].split(os.pathsep) if p and Path(p).resolve() != HERE)
    return shutil.which("codex.exe", path=path) or shutil.which("codex.cmd", path=path) or sys.exit("no codex on PATH")


def main():
    config = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "config.toml"
    servers = tomllib.loads(config.read_text(encoding="utf-8")).get("mcp_servers", {}) if config.exists() else {}
    off = [a for name in servers for a in ("-c", f"mcp_servers.{name}.enabled=false")]
    args = sys.argv[1:]
    with tempfile.TemporaryFile() as log:
        p = subprocess.Popen([real(), *args[:1], *off, *args[1:]], stdout=log, stderr=subprocess.STDOUT)
        try:
            code = p.wait(float(os.environ.get("CODEX_LIMIT", 600)))
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
            code = 124
        log.seek(0)
        sys.stdout.buffer.write(log.read())
    return code


if __name__ == "__main__":
    sys.exit(main())
