"""Turns raw per-request records into percentiles, and trials into medians with spread.

Rules from docs/workload-design.md section 6:
  * warm-up requests are discarded (only requests intended inside the measurement window count)
  * latency is reported as p50 / p95 / p99, never as an average
  * each configuration is summarized across trials as median plus min and max
"""
from __future__ import annotations

import numpy as np

from workload import ERROR, NOOP, OK, OUT_OF_STOCK, OUTCOME_NAMES, SHED, TIMEOUT, TXN_TYPES

PCTS = (50, 95, 99)
COMPLETED = (OK, OUT_OF_STOCK, NOOP, TIMEOUT)   # requests that have a meaningful latency


def _pcts(a: np.ndarray) -> dict[str, float]:
    if a.size == 0:
        return {f"p{p}": None for p in PCTS} | {"max": None}
    v = np.percentile(a, PCTS)
    return {f"p{p}": round(float(x) * 1000, 3) for p, x in zip(PCTS, v)} | {"max": round(float(a.max()) * 1000, 3)}


def summarize_trial(records: list[tuple], duration: float) -> dict:
    """records: (txn_index, intended, launched, started, ended, outcome), seconds relative to
    the start of the measurement window."""
    r = np.array(records, dtype=float).reshape(-1, 6)
    r = r[(r[:, 1] >= 0) & (r[:, 1] < duration)]          # drop warm-up and stragglers
    txn, intended, launched, started, ended, outcome = (r[:, i] for i in range(6))
    latency = ended - intended          # what the user feels (corrects coordinated omission)
    service = ended - started           # what a closed-loop tester would have reported
    lag = launched - intended           # client-side scheduling lag; should stay near zero

    def block(mask) -> dict:
        done = mask & np.isin(outcome, COMPLETED)
        counts = {name: int(np.sum(mask & (outcome == i))) for i, name in enumerate(OUTCOME_NAMES)}
        return {
            "requests": int(mask.sum()),
            "outcomes": counts,
            "latency_ms": _pcts(latency[done]),
            "service_ms": _pcts(service[done]),
        }

    per_txn = {name: block(txn == i) for i, name in enumerate(TXN_TYPES) if np.any(txn == i)}
    all_mask = np.ones_like(txn, dtype=bool)
    completed = int(np.sum(np.isin(outcome, COMPLETED)))
    return {
        "duration_s": duration,
        "throughput_tps": round(completed / duration, 2),
        "error_rate": round(float(np.mean(outcome == ERROR)) if r.size else 0.0, 5),
        "shed": int(np.sum(outcome == SHED)),
        "client_lag_ms": _pcts(lag[outcome != SHED]),
        "overall": block(all_mask),
        "per_txn": per_txn,
    }


def _spread(values: list[float | None]) -> dict:
    v = [x for x in values if x is not None]
    if not v:
        return {"median": None, "min": None, "max": None, "n": 0}
    return {"median": round(float(np.median(v)), 3), "min": round(min(v), 3),
            "max": round(max(v), 3), "n": len(v)}


def aggregate(trials: list[dict]) -> dict:
    """Median and range of every percentile across trials."""
    out = {
        "trials": len(trials),
        "throughput_tps": _spread([t["throughput_tps"] for t in trials]),
        "error_rate": _spread([t["error_rate"] for t in trials]),
        "client_lag_p99_ms": _spread([t["client_lag_ms"]["p99"] for t in trials]),
        "per_txn": {},
    }
    names = ["overall"] + [n for n in TXN_TYPES if any(n in t["per_txn"] for t in trials)]
    for name in names:
        blocks = [t["overall"] if name == "overall" else t["per_txn"].get(name) for t in trials]
        blocks = [b for b in blocks if b]
        agg = {"requests_per_trial": _spread([b["requests"] for b in blocks]),
               "errors_per_trial": _spread([b["outcomes"]["error"] for b in blocks]),
               "out_of_stock_per_trial": _spread([b["outcomes"]["out_of_stock"] for b in blocks])}
        for kind in ("latency_ms", "service_ms"):
            for p in ("p50", "p95", "p99", "max"):
                agg[f"{kind}.{p}"] = _spread([b[kind][p] for b in blocks])
        out["per_txn"][name] = agg
    return out


def fmt_spread(s: dict, digits: int = 1) -> str:
    if s["median"] is None:
        return "n/a"
    if s["n"] == 1:
        return f"{s['median']:.{digits}f}"
    return f"{s['median']:.{digits}f} [{s['min']:.{digits}f}-{s['max']:.{digits}f}]"
