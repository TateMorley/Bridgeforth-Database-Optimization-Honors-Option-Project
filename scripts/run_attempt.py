#!/usr/bin/env python3
"""Run one attempt across several tiers, one after another, with checks around each run.

    python scripts/run_attempt.py                       # Tiers 4, 3, 2 (the unattended batch)
    python scripts/run_attempt.py --tiers 1             # Tier 1 alone, attended
    python scripts/run_attempt.py --check-only          # preflight only, runs nothing

Under the hood:
  1. Preflight, before anything runs: every chosen tier has attempts/tierN/<attempt>.conf with
     the prediction and reasoning lines filled in, no earlier results folder would be
     overwritten (unless --force), WSL answers, and Postgres on port 5433 is accepting
     connections (it tries to start the service if not).
  2. For each tier it calls run_tier.py, exactly as you would by hand. Each call applies the
     tier's CPU and memory caps in WSL, restarts Postgres, then runs 3 trials of 120 s warm-up
     plus 300 s measured.
  3. After each tier it reads the Postgres log from WSL and looks for out-of-memory kills,
     then prints that tier's Stability and throughput lines from summary.md.
  4. If a tier fails, it stops (it does not push on to the next tier) and says how to recover.
  5. At the end it runs report/collect.py to rebuild report/results.csv and the charts.
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ATTEMPT = "01-working_mem-random_page_cost"
SERVICE = "postgresql@16-main"


def wsl(distro, *cmd, root=False, check=False):
    """Run a command inside WSL and return the finished process with text output."""
    base = ["wsl", "-d", distro] + (["-u", "root"] if root else []) + ["--"]
    return subprocess.run(base + list(cmd), capture_output=True, text=True, check=check)


def preflight(a):
    problems = []
    for t in a.tiers:
        rel = f"attempts/tier{t}/{a.attempt}.conf"
        path = ROOT / rel
        if not path.exists():
            problems.append(f"{rel} does not exist")
            continue
        text = path.read_text()
        for field in ("prediction", "reasoning"):
            if not re.search(rf"^# {field}:[ \t]*\S", text, re.M):
                problems.append(f"{rel}: the '# {field}:' line is blank")
        out = ROOT / "results" / "tiers" / f"tier{t}-{a.attempt}"
        if out.exists() and not a.force:
            problems.append(f"{out.relative_to(ROOT)} already exists (add --force to replace it)")
    if problems:
        print("PREFLIGHT FAILED:")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    r = wsl(a.distro, "echo", "ok")
    if r.returncode != 0 or "ok" not in r.stdout:
        sys.exit("PREFLIGHT FAILED: WSL did not answer. Open Ubuntu once and retry.")

    # Is Postgres accepting connections? If not, try to start it and wait up to 10 minutes.
    ready = lambda: wsl(a.distro, "pg_isready", "-p", "5433").returncode == 0
    if not ready():
        print("Postgres is not accepting connections; starting the service...")
        wsl(a.distro, "systemctl", "start", SERVICE, root=True)
        deadline = time.time() + 600
        while not ready():
            if time.time() > deadline:
                sys.exit("PREFLIGHT FAILED: Postgres did not come up in 10 minutes. "
                         "See 'Recovering a stuck Postgres' in docs/pc-setup.md")
            time.sleep(5)
    print("Preflight OK: files filled in, WSL answers, Postgres is up.\n")


def oom_hits(distro, minutes):
    """Return journal lines mentioning an out-of-memory kill in the last N minutes."""
    r = wsl(distro, "journalctl", "-u", SERVICE, "--since", f"{minutes} min ago", "--no-pager", root=True)
    return [ln for ln in r.stdout.splitlines() if re.search(r"OOM|killed", ln, re.I)]


def show_summary(t, attempt):
    f = ROOT / "results" / "tiers" / f"tier{t}-{attempt}" / "summary.md"
    if not f.exists():
        print(f"  (no summary.md at {f})")
        return
    for ln in f.read_text().splitlines():
        if re.search(r"stab|throughput|tx/s|error rate|WARN|saturat", ln, re.I):
            print("  " + ln.strip())


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--attempt", default=DEFAULT_ATTEMPT, help="attempt file name without .conf")
    p.add_argument("--tiers", type=int, nargs="+", default=[4, 3, 2], choices=[1, 2, 3, 4])
    p.add_argument("--force", action="store_true", help="overwrite earlier results of this attempt")
    p.add_argument("--check-only", action="store_true", help="run the preflight and stop")
    p.add_argument("--distro", default="Ubuntu-24.04")
    a = p.parse_args()

    preflight(a)
    if a.check_only:
        return

    if 1 in a.tiers:
        print("Tier 1 is at the edge of what it can survive at 1x. Stay at the PC.")
        input("Press Enter to start (Ctrl+C to cancel)... ")

    started = time.time()
    for t in a.tiers:
        print(f"=== Tier {t}, attempt {a.attempt} ===")
        t0 = time.time()
        cmd = [sys.executable, str(ROOT / "run_tier.py"), "--tier", str(t), "--attempt", a.attempt]
        if a.force:
            cmd.append("--force")
        rc = subprocess.run(cmd, cwd=ROOT).returncode
        mins = int((time.time() - t0) / 60) + 3
        if rc != 0:
            print(f"\nTier {t} FAILED (exit {rc}). Stopping here.")
            print("If Postgres was killed, see 'Recovering a stuck Postgres' in docs/pc-setup.md.")
            sys.exit(rc)
        hits = oom_hits(a.distro, mins)
        if hits:
            print(f"\n!! Tier {t}: out-of-memory kill in the Postgres log. Treat this tier's run as failed:")
            for h in hits[-3:]:
                print("   ", h)
        else:
            print(f"Tier {t}: no out-of-memory kills in the log.")
        show_summary(t, a.attempt)
        print(f"Tier {t} took {int((time.time() - t0) / 60)} min.\n")

    print("Rebuilding report/results.csv and charts...")
    subprocess.run([sys.executable, str(ROOT / "report" / "collect.py")], cwd=ROOT)
    print(f"\nAll done in {int((time.time() - started) / 60)} min.")


if __name__ == "__main__":
    main()
