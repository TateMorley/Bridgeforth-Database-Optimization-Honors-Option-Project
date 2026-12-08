#!/usr/bin/env python3
"""Gather every tier run into one table and two charts for the final report.

    python report/collect.py

Under the hood: reads results/tiers/*/summary.json (percentiles, median over trials),
adds the temp bytes spilled per trial and the live work_mem from the same run, writes
report/results.csv, then draws p95 latency per attempt and p95 against work_mem, with one
line per tier. Runs at different load levels or durations are never drawn on the same line.
"""
import csv
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report"


def rows():
    for f in sorted((ROOT / "results/tiers").glob("*/summary.json")):
        d = json.loads(f.read_text())
        m = re.match(r"tier(\d)-(.+)", d["run"]["name"])
        if not m:
            continue
        wm = next(int(s["setting"]) / 1024 for s in d["run"]["postgres"]["non_default_settings"] + 
                  [{"name": "work_mem", "setting": "4096"}] if s["name"] == "work_mem")
        for load, agg in d["by_load"].items():
            trials = [json.loads(t.read_text()) for t in f.parent.glob(f"load-{load}/trial-*/summary.json")]
            temp = statistics.median(t["db_delta"]["temp_bytes"] for t in trials) / 2**20
            for txn, s in agg["per_txn"].items():
                yield {"tier": int(m[1]), "attempt": m[2], "load": load,
                       "duration_s": d["run"]["args"]["duration"], "work_mem_mb": wm, "txn": txn,
                       "p50_ms": s["latency_ms.p50"]["median"], "p95_ms": s["latency_ms.p95"]["median"],
                       "p99_ms": s["latency_ms.p99"]["median"],
                       "throughput_tps": agg["throughput_tps"]["median"],
                       "errors": s["errors_per_trial"]["median"], "temp_mb_per_trial": round(temp, 1)}


def main():
    data = list(rows())
    if not data:
        raise SystemExit("no runs found in results/tiers/")
    with open(OUT / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=data[0])
        w.writeheader()
        w.writerows(data)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for load, dur in sorted({(r["load"], r["duration_s"]) for r in data}):
        for txn, xkey, name in (("overall", "attempt", "attempts"), ("season_report", "work_mem_mb", "work-mem")):
            sel = [r for r in data if r["load"] == load and r["duration_s"] == dur
                   and r["txn"] == txn and r["p95_ms"] is not None]
            if not sel:
                continue
            fig, ax = plt.subplots(figsize=(9, 5))
            if xkey == "attempt":
                labels = sorted({r["attempt"][:2] for r in sel})
                ax.set_xticks(range(len(labels)), labels)
            for tier in sorted({r["tier"] for r in sel}):
                pts = [r for r in sel if r["tier"] == tier]
                if xkey == "attempt":
                    pts.sort(key=lambda r: r["attempt"])
                    ax.plot([labels.index(r["attempt"][:2]) for r in pts], [r["p95_ms"] for r in pts],
                            marker="o", label=f"tier {tier}")
                else:  # other knobs differ between attempts, so show points, not a trend line
                    ax.scatter([r[xkey] for r in pts], [r["p95_ms"] for r in pts], label=f"tier {tier}")
                    ax.set_xscale("log", base=2)
            ax.set(xlabel="attempt number" if xkey == "attempt" else "work_mem (MB)",
                   ylabel=f"{txn} p95 latency (ms)", yscale="log", title=f"{load} load, {dur:g} s trials")
            ax.legend()
            fig.tight_layout()
            fig.savefig(OUT / f"{name}-{load}-{dur:g}s.png", dpi=150)
            plt.close(fig)
    print(f"wrote {OUT / 'results.csv'} and charts")


if __name__ == "__main__":
    main()
