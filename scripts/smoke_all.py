#!/usr/bin/env python3
"""Check the PC setup, then smoke-test every tier. Run on Windows, from the repo folder.

    python scripts/smoke_all.py --preflight      # confirm WSL, Postgres, data and snapshot are ready
    python scripts/smoke_all.py                  # smoke test tiers 4, 3, 2, 1 (about 15 to 20 minutes)
    python scripts/smoke_all.py --tiers 1,2      # only some tiers
    python scripts/smoke_all.py --report-only    # re-read existing smoke results, run nothing

Under the hood:
  --preflight  only reads things. It checks the Python version and packages, that Ubuntu is
               running with systemd and the postgresql@16-main service is active, that
               %UserProfile%\\.wslconfig exists, and that Windows can log in to the WSL server on
               127.0.0.1:5433 and see the 'concessions' data and the 'concessions_golden' snapshot.
  smoke test   for each tier it calls run_tier.py with 1 trial and short warm-up/measure times
               (smaller tiers get longer warm-up because their caches start cold). run_tier.py
               applies the tier's CPU/memory caps through WSL and then runs loadgen/bench.py.
               Afterwards this script reads results/tiers/tierN-00-default/summary.json and
               grades each tier on four things: zero errors, throughput within 5% of target,
               client lag p99 under 5 ms, and no warnings from the harness.

Smoke results use the same folder name as the real baseline (tierN-00-default). The real run
later uses --force to replace them. As a safety net this script refuses to overwrite a result
that has 3 or more trials, because that is a real run.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISTRO = "Ubuntu-24.04"
DSN_HOST, DSN_PORT = "127.0.0.1", 5433
# tier -> (warm-up seconds, measured seconds); small tiers warm up longer (cold cache)
SMOKE = {4: (10, 60), 3: (20, 90), 2: (20, 90), 1: (30, 120)}
LAG_LIMIT_MS = 5.0


def result_dir(tier: int) -> Path:
    return ROOT / "results" / "tiers" / f"tier{tier}-00-default"


# ---------------------------------------------------------------- preflight
def check(label: str, ok: bool, detail: str = "", fix: str = "") -> bool:
    print(f"  [{'PASS' if ok else 'FAIL'}] {label}" + (f": {detail}" if detail else ""))
    if not ok and fix:
        print(f"         fix: {fix}")
    return ok


async def db_checks() -> list[bool]:
    import asyncpg
    out = []
    try:
        conn = await asyncpg.connect(host=DSN_HOST, port=DSN_PORT, user="concessions",
                                     password="concessions", database="concessions", timeout=10)
    except Exception as e:  # noqa: BLE001 - any failure means "not ready", show it
        out.append(check("log in to Postgres in WSL (127.0.0.1:5433)", False, str(e)[:120],
                         "Part B (bootstrap) then `python db/setup.py --admin-password password`"))
        return out
    try:
        out.append(check("log in to Postgres in WSL (127.0.0.1:5433)", True))
        n = await conn.fetchval("SELECT count(*) FROM orders")
        out.append(check("history loaded", n >= 1_500_000, f"{n:,} orders (expect about 2,000,000)",
                         "python datagen/generate.py --dsn <dsn> --scale 2.0 --truncate"))
        snap = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = 'concessions_golden'")
        out.append(check("snapshot concessions_golden exists", bool(snap), "",
                         "python loadgen/prepare.py --dsn <dsn>"))
    finally:
        await conn.close()
    return out


def preflight() -> bool:
    print("Preflight (reads only, changes nothing):")
    res = [check("Python 3.11 or newer", sys.version_info >= (3, 11), sys.version.split()[0],
                 "install Python 3.11+ from python.org and tick 'Add to PATH'")]
    for mod in ("asyncpg", "numpy", "psutil", "matplotlib"):
        try:
            __import__(mod)
            res.append(check(f"python package {mod}", True))
        except ImportError:
            res.append(check(f"python package {mod}", False, "", "python -m pip install -r loadgen/requirements.txt"))
    cfg = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".wslconfig"
    res.append(check(".wslconfig exists", cfg.exists(), str(cfg),
                     "create it as in Part A step 2 of docs/pc-setup.md, then `wsl --shutdown`"))
    try:
        r = subprocess.run(["wsl", "-d", DISTRO, "-u", "root", "--", "bash", "-c",
                            "ps -p 1 -o comm=; systemctl is-active postgresql@16-main"],
                           capture_output=True, text=True, timeout=90)
        lines = r.stdout.split()
        res.append(check("Ubuntu runs systemd", lines[:1] == ["systemd"], " ".join(lines[:1]),
                         "add [boot] systemd=true to /etc/wsl.conf, then `wsl --shutdown`"))
        res.append(check("postgresql@16-main is active", lines[1:2] == ["active"], " ".join(lines[1:2]),
                         "in Ubuntu: sudo bash scripts/wsl_bootstrap.sh"))
    except (OSError, subprocess.TimeoutExpired) as e:
        res.append(check(f"Ubuntu ({DISTRO}) reachable", False, str(e)[:100],
                         "wsl --install -d Ubuntu-24.04 (Part A step 1)"))
    try:
        res += asyncio.run(db_checks())
    except ImportError:
        res.append(check("database checks", False, "asyncpg missing"))
    for t in (1, 2, 3, 4):
        res.append(check(f"attempts/tier{t}/00-default.conf and tiers/tier{t}.json",
                         (ROOT / f"attempts/tier{t}/00-default.conf").exists()
                         and (ROOT / f"tiers/tier{t}.json").exists()))
    print("Preflight " + ("passed." if all(res) else "FAILED: fix the items above, then rerun."))
    return all(res)


# ---------------------------------------------------------------- smoke tests
def is_real_run(tier: int) -> bool:
    f = result_dir(tier) / "summary.json"
    if not f.exists():
        return False
    try:
        return json.loads(f.read_text())["run"]["args"]["trials"] >= 3
    except (KeyError, ValueError):
        return False


def run_smoke(tier: int) -> bool:
    if is_real_run(tier):
        print(f"\nTier {tier}: results/tiers/tier{tier}-00-default is a real run (3+ trials). "
              "Skipping so it is not overwritten.")
        return False
    warm, dur = SMOKE[tier]
    print(f"\n=== Tier {tier}: smoke test, 1 trial, {warm}s warm-up + {dur}s measured ===", flush=True)
    cmd = [sys.executable, str(ROOT / "run_tier.py"), "--tier", str(tier), "--attempt", "00-default",
           "--trials", "1", "--warmup", str(warm), "--duration", str(dur), "--force"]
    return subprocess.run(cmd, cwd=ROOT).returncode == 0


def grade(tier: int) -> dict | None:
    f = result_dir(tier) / "summary.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text())
    label = next(iter(d["by_load"]))
    agg, info = d["by_load"][label], d["run"]["loads"][label]
    target, thr = info["target_rate_tps"], agg["throughput_tps"]["median"]
    lag, err = agg["client_lag_p99_ms"]["median"], agg["error_rate"]["median"]
    ov = agg["per_txn"]["overall"]
    slowest = max(((k, v["latency_ms.p95"]["median"]) for k, v in agg["per_txn"].items()
                   if k != "overall" and v["latency_ms.p95"]["median"] is not None),
                  key=lambda kv: kv[1], default=("n/a", 0))
    problems = []
    if err:
        problems.append(f"error rate {err}")
    if thr is None or thr < 0.95 * target:
        problems.append(f"throughput {thr} below 95% of target {target:.1f}")
    if lag is None or lag >= LAG_LIMIT_MS:
        problems.append(f"client lag p99 {lag} ms (want < {LAG_LIMIT_MS:g})")
    problems += info.get("warnings", [])
    return {"tier": tier, "load": label, "target": target, "tps": thr, "lag": lag, "err": err,
            "p50": ov["latency_ms.p50"]["median"], "p95": ov["latency_ms.p95"]["median"],
            "p99": ov["latency_ms.p99"]["median"], "slowest": slowest, "problems": problems}


def report(tiers: list[int]) -> bool:
    print("\n" + "=" * 78 + "\nSMOKE TEST RESULTS (load = real halftime rate, 1 trial each)\n" + "=" * 78)
    print(f"{'tier':<5}{'target':>8}{'got':>8}{'lag p99':>9}{'errors':>8}{'p50':>8}{'p95':>8}{'p99':>8}  verdict")
    allgood = True
    for t in tiers:
        g = grade(t)
        if g is None:
            print(f"{t:<5}{'no results':>8}  FAILED to run")
            allgood = False
            continue
        f = lambda x, n=1: "n/a" if x is None else f"{x:.{n}f}"  # noqa: E731
        print(f"{t:<5}{f(g['target']):>8}{f(g['tps']):>8}{f(g['lag']):>9}{f(g['err'], 4):>8}"
              f"{f(g['p50']):>8}{f(g['p95']):>8}{f(g['p99']):>8}  {'OK' if not g['problems'] else 'CHECK'}")
        print(f"      slowest by p95: {g['slowest'][0]} ({g['slowest'][1]:.0f} ms)")
        for p in g["problems"]:
            print(f"      - {p}")
        allgood &= not g["problems"]
    print("\nIf any tier says CHECK, read results/tiers/tierN-00-default/summary.md before the real runs.")
    print("If a SMALL tier cannot keep up with the target, stop: the plan says to lower the load for ALL tiers.")
    return allgood


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--preflight", action="store_true", help="only check the setup")
    p.add_argument("--tiers", default="4,3,2,1", help="comma list, run in this order")
    p.add_argument("--report-only", action="store_true", help="grade existing results, run nothing")
    p.add_argument("--skip-preflight", action="store_true")
    a = p.parse_args()
    tiers = [int(x) for x in a.tiers.split(",")]
    if any(t not in SMOKE for t in tiers):
        sys.exit("tiers must be from 1,2,3,4")
    if a.preflight:
        sys.exit(0 if preflight() else 1)
    if not a.report_only:
        if not a.skip_preflight and not preflight():
            sys.exit(1)
        start = time.time()
        for t in tiers:
            if not run_smoke(t):
                print(f"Tier {t}: the run did not complete. Scroll up for the error, then rerun "
                      f"`python scripts/smoke_all.py --tiers {t} --skip-preflight`.")
        print(f"\nTotal time: {(time.time() - start) / 60:.1f} minutes")
    sys.exit(0 if report(tiers) else 1)


if __name__ == "__main__":
    main()
