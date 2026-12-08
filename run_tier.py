#!/usr/bin/env python3
"""Run one tier + attempt from Windows: configure the WSL server, then benchmark it.

    python run_tier.py --tier 4 --attempt 00-default
    python run_tier.py --tier 4 --attempt 01-more-work-mem --load 1

Under the hood:
  1. refuses attempts whose prediction is still blank
  2. holds a WSL session open so Windows does not shut the Linux VM down mid-run
  3. calls scripts/wsl_apply.py inside WSL, which restarts Postgres with the tier's limits
  4. runs loadgen/bench.py on Windows (so the load generator is outside the tier's limits),
     with 3 trials, saving to results/tiers/tierN-<attempt>/
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DSN = "postgresql://concessions:concessions@127.0.0.1:5433/concessions"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tier", type=int, required=True, choices=[1, 2, 3, 4])
    p.add_argument("--attempt", required=True, help="file name in attempts/tierN/ without .conf")
    p.add_argument("--load", default="1")
    p.add_argument("--trials", type=int, default=3)
    p.add_argument("--warmup", type=float, default=120)
    p.add_argument("--duration", type=float, default=300)
    p.add_argument("--distro", default="Ubuntu-24.04")
    p.add_argument("--force", action="store_true", help="overwrite an earlier run of this attempt")
    a = p.parse_args()

    rel = f"attempts/tier{a.tier}/{a.attempt}.conf"
    text = (ROOT / rel).read_text()
    for field in ("prediction", "reasoning"):
        if not re.search(rf"^# {field}:[ \t]*\S", text, re.M):
            sys.exit(f"{rel}: fill in the '# {field}:' line before running")

    wsl = ["wsl", "-d", a.distro]
    keepalive = subprocess.Popen([*wsl, "--", "sleep", "infinity"])
    try:
        root = subprocess.run([*wsl, "--", "wslpath", "-a", ROOT.as_posix()],
                              check=True, capture_output=True, text=True).stdout.strip()
        subprocess.run([*wsl, "-u", "root", "--cd", root, "--", "python3", "scripts/wsl_apply.py",
                        "--tier", str(a.tier), "--attempt", rel], check=True)
        time.sleep(5)  # give Windows a moment to forward the restarted port
        subprocess.run([sys.executable, str(ROOT / "loadgen/bench.py"),
                        "--dsn", DSN, "--results-dir", "results/tiers",
                        "--name", f"tier{a.tier}-{a.attempt}", "--load", a.load,
                        "--trials", str(a.trials), "--warmup", str(a.warmup),
                        "--duration", str(a.duration), *(["--force"] if a.force else []),
                        "--note", f"tier {a.tier} (limits in tiers/tier{a.tier}.json), attempt {rel}"],
                       check=True)
    finally:
        keepalive.terminate()


if __name__ == "__main__":
    main()
