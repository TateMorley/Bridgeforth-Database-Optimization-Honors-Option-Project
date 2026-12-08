#!/usr/bin/env python3
"""Turn the WSL Postgres server into one tier plus one attempt. Runs inside Ubuntu as root.

    sudo python3 scripts/wsl_apply.py --tier 1 --attempt attempts/tier1/00-default.conf

Under the hood:
  1. checks that the attempt file sets all 10 knobs and nothing else
  2. writes two files into /etc/postgresql/16/main/conf.d (the tier's settings and the knobs)
  3. writes a systemd drop-in that caps the server's CPU time (CPUQuota) and memory
     (MemoryMax, which includes file cache; swap is disabled)
  4. stops Postgres, flushes Linux's file cache so no tier inherits warm data, starts it
  5. reads back the live settings and the kernel's limits, and fails if any differ

Use --dry-run to print the files without touching the system.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONF_D = Path("/etc/postgresql/16/main/conf.d")
UNIT = "postgresql@16-main.service"
DROPIN = Path(f"/etc/systemd/system/{UNIT}.d/tier.conf")
PORT = "5433"


def parse(path: Path) -> dict:
    out = {}
    for line in path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            key, _, value = line.partition("=")
            if key.strip() in out:
                sys.exit(f"{path}: {key.strip()} is listed twice")
            out[key.strip()] = value.strip()
    return out


def render(settings: dict) -> str:
    return "".join(f"{k} = {v}\n" for k, v in settings.items())


def run(*cmd) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()


def sql(query: str) -> str:
    return run("runuser", "-u", "postgres", "--", "psql", "-p", PORT, "-XAtc", query)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--tier", type=int, required=True, choices=[1, 2, 3, 4])
    p.add_argument("--attempt", required=True)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()

    tier = json.loads((ROOT / f"tiers/tier{a.tier}.json").read_text())
    knobs = parse(ROOT / a.attempt)
    wanted = set(parse(ROOT / "attempts/tier1/00-default.conf"))
    if set(knobs) != wanted:
        sys.exit(f"attempt file must set exactly the 10 knobs. missing: {sorted(wanted - set(knobs))} "
                 f"unexpected: {sorted(set(knobs) - wanted)}")
    class_conf = (ROOT / "tiers/base.conf").read_text() + render(tier["settings"])
    dropin = (f"[Service]\nCPUQuota={tier['cpu_quota_percent']}%\n"
              f"MemoryMax={tier['memory_max']}\nMemorySwapMax=0\n")
    if a.dry_run:
        print(class_conf, render(knobs), dropin, sep="\n---\n")
        return

    (CONF_D / "90-tier.conf").write_text(class_conf)
    (CONF_D / "95-knobs.conf").write_text(render(knobs))
    DROPIN.parent.mkdir(parents=True, exist_ok=True)
    DROPIN.write_text(dropin)
    run("systemctl", "daemon-reload")
    # ALTER SYSTEM writes postgresql.auto.conf, which would override the files above
    sql("ALTER SYSTEM RESET ALL")
    run("systemctl", "stop", UNIT)
    run("sync")
    Path("/proc/sys/vm/drop_caches").write_text("3\n")
    run("systemctl", "start", UNIT)

    bad = []
    for name, value in {**tier["settings"], **knobs}.items():
        v = str(value).strip("'")
        # compare in Postgres's own units so "1GB" and "1024MB" count as equal
        if re.fullmatch(r"\d+(kB|MB|GB|ms|s|min)", v):
            fn = "pg_size_bytes" if v.endswith("B") else None
            if fn:
                same = sql(f"SELECT pg_size_bytes(current_setting('{name}')) = pg_size_bytes('{v}')") == "t"
            else:
                same = sql(f"SELECT current_setting('{name}')::interval = '{v}'::interval") == "t"
        else:
            same = float(sql(f"SHOW {name}")) == float(v)
        if not same:
            bad.append(f"{name}: wanted {v}, server has {sql(f'SHOW {name}')}")

    cg = Path("/sys/fs/cgroup") / run("systemctl", "show", "-p", "ControlGroup", "--value", UNIT).lstrip("/")
    unit = {"M": 2**20, "G": 2**30}[tier["memory_max"][-1]]
    want_mem = int(tier["memory_max"][:-1]) * unit
    mem = (cg / "memory.max").read_text().strip()
    quota, period = (cg / "cpu.max").read_text().split()
    if mem != str(want_mem):
        bad.append(f"memory cap not applied: memory.max={mem}")
    if quota == "max" or round(100 * int(quota) / int(period)) != tier["cpu_quota_percent"]:
        bad.append(f"CPU cap not applied: cpu.max={quota} {period}")
    if bad:
        sys.exit("VERIFY FAILED\n  " + "\n  ".join(bad))
    print(f"tier {a.tier} ready: {tier['cpu_quota_percent']}% CPU, {tier['memory_max']} memory, knobs verified")


if __name__ == "__main__":
    main()
