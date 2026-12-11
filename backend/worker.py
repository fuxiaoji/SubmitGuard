"""Single-job, offline, unprivileged TeX worker. Only the spool volume is shared."""

import os
import re
import time
from pathlib import Path

from .files import compile_latex


def serve():
    root = Path("/spool")
    if os.getuid() == 0 or os.getenv("SG_TEX_WORKER") != "1":
        raise SystemExit("refusing privileged worker")
    while True:
        for flag in root.glob("*/ready"):
            job = flag.parent
            if not re.fullmatch("[a-f0-9]{32}", job.name):
                continue
            try:
                flag.rename(job / "started")
                name = (job / "started").read_text("utf8")
                if Path(name).name != name or not name.endswith(".tex"):
                    raise ValueError("unsafe input")
                ok, log = compile_latex(job / "input" / name, job / "input", job / "result.pdf")
            except Exception as e:
                ok = False
                log = "worker: " + type(e).__name__
            if job.exists():
                (job / "transcript").write_text(log, encoding="utf8")
                (job / "done").write_text("1" if ok else "0")
        time.sleep(0.15)


if __name__ == "__main__":
    serve()
