#!/usr/bin/env python3
"""Benchmark harness: runs repeated, reset-to-identical trials and records everything.

    # the baseline: 5 trials at 1x and 10x real halftime load
    python loadgen/bench.py --name baseline --load 1,10

    # an experiment: same thing, with a schema change applied to each fresh copy
    python loadgen/bench.py --name exp01-fk-indexes --load 1,10 --apply experiments/exp01.sql

    # compare them
    python loadgen/compare.py results/baseline results/exp01-fk-indexes

Each trial:
  1. drops the bench database and re-creates it from the snapshot (prepare.py), so every
     trial starts from identical data
  2. runs any --apply SQL files, then ANALYZE, then CHECKPOINT (so a checkpoint does not land
     in the middle of the measurement)
  3. runs warm-up + measurement with the open-loop engine; pg_stat_statements is reset at
     the moment warm-up ends so it only covers the measurement window
  4. saves raw requests, a summary, pg_stat_statements, and table/database statistics

At the end it writes results/<name>/summary.md (human-readable) and summary.json (for
compare.py), plus plans.txt with EXPLAIN (ANALYZE, BUFFERS) of every workload query.
"""
from __future__ import annotations

import argparse
import asyncio
import csv
import gzip
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import asyncpg

from engine import run_load, total_rate
from explain import capture_plans
from stats import aggregate, fmt_spread, summarize_trial
from workload import DEFAULT_MIX, OUTCOME_NAMES, TXN_TYPES, Workload

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
DEFAULT_DSN = "postgresql://concessions:concessions@localhost:5432/concessions"
WATCH_TABLES = ["orders", "order_items", "order_status_history",
                "stand_inventory_finished", "stand_inventory_raw"]


def parse_mix(text: str | None) -> dict[str, float]:
    mix = dict(DEFAULT_MIX)
    if text:
        for part in text.split(","):
            k, v = part.split("=")
            if k.strip() not in mix:
                raise SystemExit(f"--mix: unknown transaction {k!r}; choose from {TXN_TYPES}")
            mix[k.strip()] = float(v)
    return mix


async def reset_bench_db(dsn: str, snapshot: str, bench: str):
    admin = await asyncpg.connect(dsn, database="postgres")
    try:
        await admin.execute(f'DROP DATABASE IF EXISTS "{bench}" WITH (FORCE)')
        await admin.execute(f'CREATE DATABASE "{bench}" TEMPLATE "{snapshot}" STRATEGY FILE_COPY')
    finally:
        await admin.close()


async def db_stats(conn) -> dict:
    db = dict(await conn.fetchrow(
        "SELECT xact_commit, xact_rollback, deadlocks, blks_read, blks_hit, temp_files, temp_bytes, "
        "tup_returned, tup_fetched, tup_inserted, tup_updated, conflicts "
        "FROM pg_stat_database WHERE datname = current_database()"))
    tables = {r["relname"]: {k: r[k] for k in r.keys() if k != "relname"} for r in await conn.fetch(
        "SELECT relname, n_live_tup, n_dead_tup, n_tup_upd, n_tup_hot_upd, seq_scan, idx_scan, "
        "autovacuum_count, autoanalyze_count, pg_total_relation_size(relid) AS total_bytes "
        "FROM pg_stat_user_tables WHERE relname = ANY($1::text[])", WATCH_TABLES)}
    return {"database": db, "tables": tables}


async def statements(conn) -> list[dict]:
    rows = await conn.fetch(
        "SELECT queryid, calls, round(total_exec_time::numeric, 2) AS total_ms, "
        "round(mean_exec_time::numeric, 3) AS mean_ms, rows, shared_blks_hit, shared_blks_read, "
        "temp_blks_written, regexp_replace(query, '\\s+', ' ', 'g') AS query "
        "FROM pg_stat_statements WHERE dbid = (SELECT oid FROM pg_database WHERE datname = current_database()) "
        "ORDER BY total_exec_time DESC LIMIT 30")
    return [{k: (float(v) if hasattr(v, "is_finite") else v) for k, v in dict(r).items()} for r in rows]


def environment(args) -> dict:
    def git(*cmd):
        try:
            return subprocess.run(["git", *cmd], cwd=PROJECT, capture_output=True, text=True,
                                  timeout=5).stdout.strip()
        except Exception:  # noqa: BLE001
            return None
    return {
        "started_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "command": " ".join(sys.argv),
        "git_commit": git("rev-parse", "--short", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain", "--", ".")),
        "host": hardware(),
    }


def hardware() -> dict:
    """What machine produced these numbers. Saved with every run so results stay traceable."""
    cpu = platform.processor()
    try:
        if sys.platform == "win32":
            import winreg
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                               r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            cpu = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        elif Path("/proc/cpuinfo").exists():
            cpu = next(l.split(":", 1)[1].strip()
                       for l in open("/proc/cpuinfo") if l.startswith("model name"))
    except Exception:  # noqa: BLE001
        pass
    ram_gb = None
    try:
        import psutil
        ram_gb = round(psutil.virtual_memory().total / 2**30, 1)
    except Exception:  # noqa: BLE001
        pass
    return {"platform": platform.platform(), "node": platform.node(), "cpu": cpu,
            "cpu_count": os.cpu_count(), "ram_gb": ram_gb, "python": platform.python_version()}


def write_raw(path: Path, records: list[tuple]):
    with gzip.open(path, "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["txn", "intended_s", "launched_s", "started_s", "ended_s", "outcome"])
        for t, i, l, s, e, o in records:
            if i >= 0:
                w.writerow([TXN_TYPES[t], f"{i:.6f}", f"{l:.6f}",
                           f"{s:.6f}", f"{e:.6f}", OUTCOME_NAMES[o]])


def summary_markdown(name: str, run: dict, by_load: dict[str, dict]) -> str:
    a = run["args"]
    lines = [f"# {name}", "",
             f"- Started: {run['env']['started_utc']}  commit `{run['env']['git_commit']}`"
             f"{' (uncommitted changes)' if run['env']['git_dirty'] else ''}",
             f"- Postgres: {run['postgres']['version']}",
             f"- Host: {run['env']['host']['cpu']}, {run['env']['host']['cpu_count']} logical CPUs, "
             f"{run['env']['host']['ram_gb']} GB RAM, {run['env']['host']['platform']}",
             f"- Trials: {a['trials']} x ({a['warmup']:g} s warm-up + {a['duration']:g} s measured), pool {a['pool']}",
             f"- Applied: {', '.join(a['apply']) or 'nothing (baseline schema)'}",
             f"- Planted: {', '.join(a['plant']) or 'none'}",
             f"- Skew: s_item={a['s_item']} s_stand={a['s_stand']} s_customer={a['s_customer']}",
             ""]
    if a.get("note"):
        lines += [f"> {a['note']}", ""]
    lines += ["Latency is measured from the intended send time (includes queueing). "
              "Cells are median across trials [min-max], in milliseconds.", ""]
    for load, agg in by_load.items():
        info = run["loads"][load]
        lines += [f"## {load} load ({info['target_rate_tps']:.1f} tx/s target)", "",
                  f"Throughput {fmt_spread(agg['throughput_tps'])} tx/s, "
                  f"client lag p99 {fmt_spread(agg['client_lag_p99_ms'])} ms, "
                  f"error rate {fmt_spread(agg['error_rate'], 4)}", "",
                  "| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |",
                  "|---|---|---|---|---|---|---|---|"]
        for txn, s in agg["per_txn"].items():
            lines.append(
                f"| {'**overall**' if txn == 'overall' else txn} | {fmt_spread(s['requests_per_trial'], 0)} "
                f"| {fmt_spread(s['latency_ms.p50'], 2)} | {fmt_spread(s['latency_ms.p95'], 2)} "
                f"| {fmt_spread(s['latency_ms.p99'], 2)} | {fmt_spread(s['service_ms.p99'], 2)} "
                f"| {fmt_spread(s['errors_per_trial'], 0)} | {fmt_spread(s['out_of_stock_per_trial'], 0)} |")
        stab = info.get("stability")
        if stab:
            lines += ["", f"Stability: overall p95 varies {stab['overall_p95_spread_pct']:.0f}% across trials "
                      f"(max-min as % of median). {stab['verdict']}"]
        if info.get("warnings"):
            lines += [""] + [f"- WARNING: {w}" for w in info["warnings"]]
        lines.append("")
    return "\n".join(lines)


async def main_async(args):
    out = PROJECT / args.results_dir / args.name
    if out.exists() and any(out.iterdir()) and not args.force:
        raise SystemExit(f"{out} already exists. Pick a new --name or pass --force to overwrite.")
    out.mkdir(parents=True, exist_ok=True)

    mix = parse_mix(args.mix)
    plants = set(args.plant)
    apply_sql = []
    for f in args.apply:
        p = Path(f)
        if not p.exists():
            p = PROJECT / f
        apply_sql.append((f, p.read_text()))
    loads = [float(x) for x in args.load.split(",")]
    bench_dsn_db = args.bench_db

    conn = await asyncpg.connect(args.dsn, database="postgres")
    try:
        if not await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", args.snapshot):
            raise SystemExit(
                f"Snapshot database {args.snapshot!r} not found. Run: python loadgen/prepare.py")
        pg = {"version": await conn.fetchval("SHOW server_version"),
              "non_default_settings": [dict(r) for r in await conn.fetch(
                  "SELECT name, setting, unit, source FROM pg_settings "
                  "WHERE source NOT IN ('default', 'override', 'client', 'session') ORDER BY name")]}
    finally:
        await conn.close()

    run = {"name": args.name, "args": vars(args), "mix": mix, "env": environment(args),
           "postgres": pg, "loads": {}}
    by_load: dict[str, dict] = {}

    for load in loads:
        label = f"{load:g}x"
        rate = total_rate(load, mix)
        print(f"\n=== {args.name}: {label} load = {rate:.1f} tx/s, {args.trials} trials ===", flush=True)
        trial_summaries = []
        for k in range(1, args.trials + 1):
            tdir = out / f"load-{label}" / f"trial-{k}"
            tdir.mkdir(parents=True, exist_ok=True)
            print(f"  trial {k}/{args.trials}: restoring snapshot ...", flush=True)
            t_reset = time.time()
            await reset_bench_db(args.dsn, args.snapshot, bench_dsn_db)
            c = await asyncpg.connect(args.dsn, database=bench_dsn_db)
            try:
                for fname, sql in apply_sql:
                    print(f"    applying {fname}", flush=True)
                    await c.execute(sql)
                if apply_sql:
                    await c.execute("ANALYZE")
                await c.execute("CHECKPOINT")
                print(f"    ready in {time.time() - t_reset:.1f}s; running {args.warmup:g}s warm-up + "
                      f"{args.duration:g}s measured", flush=True)

                before: dict = {}

                async def warm_done():
                    await c.execute("SELECT pg_stat_statements_reset()")
                    before.update(await db_stats(c))

                bench_dsn = f"{args.dsn.rsplit('/', 1)[0]}/{bench_dsn_db}"
                wl = Workload(args.s_item, args.s_stand, args.s_customer, plants)
                records, info = await run_load(
                    bench_dsn, load=load, warmup=args.warmup, duration=args.duration, mix=mix,
                    workload=wl, seed=args.seed + k, pool_size=args.pool,
                    max_inflight=args.max_inflight, on_warmup_done=warm_done)
                after = await db_stats(c)
                stmts = await statements(c)
            finally:
                await c.close()

            summ = summarize_trial(records, args.duration)
            summ["engine"] = info
            summ["db_before"], summ["db_after"] = before, after
            d0, d1 = before.get("database", {}), after["database"]
            summ["db_delta"] = {k2: d1[k2] - d0.get(k2, 0) for k2 in d1}
            (tdir / "summary.json").write_text(json.dumps(summ, indent=2, default=str))
            (tdir / "pg_stat_statements.json").write_text(json.dumps(stmts, indent=2, default=str))
            if not args.no_raw:
                write_raw(tdir / "requests.csv.gz", records)
            trial_summaries.append(summ)
            o = summ["overall"]["latency_ms"]
            print(f"    done: {summ['throughput_tps']:.1f} tx/s, overall p50 {o['p50']} ms, "
                  f"p95 {o['p95']} ms, p99 {o['p99']} ms, errors {summ['overall']['outcomes']['error']}, "
                  f"deadlocks {summ['db_delta'].get('deadlocks')}", flush=True)

        agg = aggregate(trial_summaries)
        by_load[label] = agg
        warnings = []
        lag = agg["client_lag_p99_ms"]["median"]
        if lag is not None and lag > 20:
            warnings.append(f"client lag p99 is {lag:.0f} ms: the load generator itself may be the "
                            "bottleneck at this rate, so latency here is partly client-side.")
        thr = agg["throughput_tps"]["median"]
        if thr is not None and thr < 0.95 * rate:
            warnings.append(f"achieved throughput {thr:.0f} tx/s is below the {rate:.0f} tx/s target: "
                            "the system is past saturation at this load.")
        stability = None
        ov = agg["per_txn"]["overall"]["latency_ms.p95"]
        if ov["n"] >= 2 and ov["median"]:
            pct = 100 * (ov["max"] - ov["min"]) / ov["median"]
            stability = {"overall_p95_spread_pct": round(pct, 1),
                         "verdict": "Stable enough to tune against." if pct <= 15 else
                         "NOT stable: tighten the environment before trusting small improvements."}
        run["loads"][label] = {"target_rate_tps": rate,
                               "warnings": warnings, "stability": stability}

    print("\ncapturing query plans ...", flush=True)
    plans = await capture_plans(f"{args.dsn.rsplit('/', 1)[0]}/{bench_dsn_db}", plants)
    (out / "plans.txt").write_text(plans)

    (out / "run.json").write_text(json.dumps(run, indent=2, default=str))
    (out / "summary.json").write_text(json.dumps({"run": run,
                                                  "by_load": by_load}, indent=2, default=str))
    md = summary_markdown(args.name, run, by_load)
    (out / "summary.md").write_text(md)
    print("\n" + md)
    print(f"results written to {out}")


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--name", required=True, help="results go to results/<name>/")
    p.add_argument("--load", default="1",
                   help="comma list of multipliers of real halftime load, e.g. 1,10,50")
    p.add_argument("--trials", type=int, default=5)
    p.add_argument("--warmup", type=float, default=60, help="seconds, discarded")
    p.add_argument("--duration", type=float, default=300, help="seconds measured")
    p.add_argument("--apply", action="append", default=[],
                   help="SQL file run on each fresh copy (repeatable)")
    p.add_argument("--plant", action="append", default=[],
                   help="planted pathology: n_plus_one, type_mismatch, function_on_column (repeatable)")
    p.add_argument("--s-item", type=float, default=1.1)
    p.add_argument("--s-stand", type=float, default=0.8)
    p.add_argument("--s-customer", type=float, default=0.9)
    p.add_argument("--mix", help="override weights, e.g. place_order=20,browse_menu=35")
    p.add_argument("--pool", type=int, default=40,
                   help="database connections used by the load generator")
    p.add_argument("--max-inflight", type=int, default=5000,
                   help="requests beyond this are shed, not sent")
    p.add_argument("--seed", type=int, default=374)
    p.add_argument("--dsn", default=DEFAULT_DSN,
                   help="server to use (database name part is ignored)")
    p.add_argument("--snapshot", default="concessions_golden")
    p.add_argument("--bench-db", default="concessions_bench")
    p.add_argument("--results-dir", default="results")
    p.add_argument("--note", default="", help="free text saved with the results")
    p.add_argument("--no-raw", action="store_true", help="skip per-request CSV (smaller results)")
    p.add_argument("--force", action="store_true", help="overwrite an existing results/<name>")
    args = p.parse_args()
    if sys.platform != "win32":
        try:
            import uvloop  # optional, faster event loop on Linux/macOS
            uvloop.install()
        except ImportError:
            pass
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
