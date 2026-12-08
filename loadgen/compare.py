#!/usr/bin/env python3
"""Before/after comparison of two bench.py runs.

    python loadgen/compare.py results/tiers/tier4-00-default results/tiers/tier4-01-name
    python loadgen/compare.py results/tiers/tier4-00-default results/tiers/tier4-01-name --metric p95 --out table.md

Verdict rule (docs/workload-design.md section 6): a change counts as better only if it beats
the trial-to-trial spread. Concretely:
    better         every experiment trial beat every baseline trial (ranges do not overlap)
    worse          every experiment trial was slower than every baseline trial
    within noise   the ranges overlap, so the difference is not distinguishable from wobble
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from stats import fmt_spread


def load(path: str) -> dict:
    p = Path(path)
    if p.is_dir():
        p = p / "summary.json"
    return json.loads(p.read_text())


def verdict(b: dict, e: dict) -> str:
    if b["median"] is None or e["median"] is None:
        return "n/a"
    if b["n"] < 2 or e["n"] < 2:
        return "n/a (need 2+ trials each)"
    if e["max"] < b["min"]:
        return "**better**"
    if e["min"] > b["max"]:
        return "**worse**"
    return "within noise"


def factor(b: float | None, e: float | None) -> str:
    if not b or not e:
        return "n/a"
    return f"{b / e:.1f}x faster" if e < b else f"{e / b:.1f}x slower"


def compare(base: dict, exp: dict, metrics: list[str]) -> str:
    bname, ename = base["run"]["name"], exp["run"]["name"]
    out = [f"# {ename} vs {bname}", "",
           f"- baseline applied: {', '.join(base['run']['args']['apply']) or 'nothing'}; "
           f"planted: {', '.join(base['run']['args']['plant']) or 'none'}",
           f"- experiment applied: {', '.join(exp['run']['args']['apply']) or 'nothing'}; "
           f"planted: {', '.join(exp['run']['args']['plant']) or 'none'}",
           "", "Latency in ms from intended send time; median across trials [min-max].", ""]
    loads = [l for l in base["by_load"] if l in exp["by_load"]]
    if not loads:
        return "\n".join(out + ["No load level in common between the two runs."])
    for load in loads:
        b, e = base["by_load"][load], exp["by_load"][load]
        out += [f"## {load} load", "",
                f"Throughput: {fmt_spread(b['throughput_tps'])} -> {fmt_spread(e['throughput_tps'])} tx/s", "",
                "| transaction | metric | baseline | experiment | change | verdict |",
                "|---|---|---|---|---|---|"]
        for txn in b["per_txn"]:
            if txn not in e["per_txn"]:
                continue
            for m in metrics:
                key = f"latency_ms.{m}"
                bs, es = b["per_txn"][txn][key], e["per_txn"][txn][key]
                out.append(f"| {txn} | {m} | {fmt_spread(bs, 2)} | {fmt_spread(es, 2)} "
                           f"| {factor(bs['median'], es['median'])} | {verdict(bs, es)} |")
        out.append("")
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("baseline")
    p.add_argument("experiment")
    p.add_argument("--metric", action="append", help="p50, p95, p99 (repeatable; default all three)")
    p.add_argument("--out", help="also write the markdown to this file")
    a = p.parse_args()
    md = compare(load(a.baseline), load(a.experiment), a.metric or ["p50", "p95", "p99"])
    print(md)
    if a.out:
        Path(a.out).write_text(md + "\n")


if __name__ == "__main__":
    main()
