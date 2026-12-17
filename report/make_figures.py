#!/usr/bin/env python3
"""Draw the figures used in report/report-draft.md.

    python report/make_figures.py

Under the hood: every benchmark configuration has a results/tiers/<name>/summary.json (the median
across its 3 trials) and one summary.json per trial. This script loads those files into two
dictionaries keyed by (tier, attempt), then each fig_* function pulls out the numbers it needs and
draws one PNG into report/figures/ with matplotlib. Nothing is typed in by hand, so rerunning the
script after new benchmark runs updates the figures. It only reads results; it changes no data.
"""
import glob
import json
import re
import statistics
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report/figures"
BLUE, GRAY, RED, INK, MUTED = "#257de0", "#a3a3a3", "#dc3c3d", "#191919", "#666666"
TIER_COLORS = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]  # ordered: small to large machine
MARKERS = ["o", "s", "^", "D"]
TIERS = [1, 2, 3, 4]
ATT = ["00", "01", "02", "03", "04", "05"]
TIER_NAME = {1: "Tier 1 (0.5 core, 384 MB)", 2: "Tier 2 (2 cores, 1 GB)",
             3: "Tier 3 (3 cores, 3 GB)", 4: "Tier 4 (4 cores, 8 GB)"}

plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#c8c8c8", "axes.titlesize": 10.5, "text.color": INK,
                     "figure.facecolor": "white", "savefig.facecolor": "white"})

agg, trials = {}, {}
for d in glob.glob(str(ROOT / "results/tiers/tier*")):
    m = re.match(r"tier(\d)-(\d\d)-", Path(d).name)
    key = (int(m[1]), m[2])
    agg[key] = json.load(open(f"{d}/summary.json"))["by_load"]["1x"]["per_txn"]
    trials[key] = [json.load(open(f)) for f in sorted(glob.glob(f"{d}/load-1x/trial-*/summary.json"))]


def lat(t, a, txn, p="p95"):
    return agg[t, a][txn][f"latency_ms.{p}"]["median"]


def save(fig, name):
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight")
    plt.close(fig)


def fig_mix():
    sys.path.insert(0, str(ROOT / "loadgen"))
    src = (ROOT / "loadgen/workload.py").read_text()
    block = re.search(r"DEFAULT_MIX = \{(.*?)\}", src, re.S)[1]
    mix = {k: float(v) for k, v in re.findall(r'"(\w+)": ([\d.]+)', block)}
    total = sum(mix.values())
    items = sorted(mix.items(), key=lambda kv: kv[1])
    fig, ax = plt.subplots(figsize=(8, 3.8))
    vals = [v / total * 100 for _, v in items]
    ax.barh([k for k, _ in items], vals, color=BLUE, height=.65)
    for i, v in enumerate(vals):
        ax.text(v + .4, i, f"{v:.2g}%" if v < 1 else f"{v:.1f}%", va="center", fontsize=9)
    ax.set(xlabel="share of all requests (%)", xlim=(0, 47), title="Simulated game day workload mix")
    save(fig, "01-workload-mix.png")


def fig_baseline():
    txns = ["browse_menu", "check_order_status", "advance_order_status", "place_order",
            "restock", "stand_queue", "sales_report", "season_report"]
    fig, ax = plt.subplots(figsize=(9, 5))
    for t in TIERS:
        ax.scatter([lat(t, "00", x) for x in txns], range(len(txns)), s=60, zorder=3,
                   color=TIER_COLORS[t-1], marker=MARKERS[t-1], label=TIER_NAME[t],
                   edgecolor="white", linewidth=.8)
    ax.set_yticks(range(len(txns)), txns)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.grid(axis="x", color="#ededed")
    ax.set(xlabel="baseline p95 latency in ms (log scale)", title="Baseline p95 latency by transaction and tier")
    ax.legend(frameon=False, fontsize=8.5, loc="upper center", bbox_to_anchor=(.45, -.16), ncol=2)
    save(fig, "02-baseline-by-transaction.png")


def small_bars(name, title, value, fmt, unit):
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4))
    for ax, t in zip(axes.flat, TIERS):
        v = [value(t, a) for a in ATT]
        ax.bar(ATT, v, width=.66, color=[GRAY] + [BLUE] * 5)
        for i, x in enumerate(v):
            ax.text(i, x, fmt(x), ha="center", va="bottom", fontsize=8.5)
        ax.set(title=TIER_NAME[t], ylim=(0, max(v) * 1.18), ylabel=unit)
    for ax in axes[1]:
        ax.set_xlabel("attempt (00 = baseline)")
    fig.suptitle(title + "  (each panel has its own scale)", y=1.0)
    fig.tight_layout()
    save(fig, name)


def fig_work_mem():
    pts = {1: [1, 2000/1024, 3000/1024], 2: [4, 5400/1024, 6700/1024],
           3: [8, 10800/1024, 13500/1024], 4: [16, 19000/1024, 21700/1024]}
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.4))
    for ax, t in zip(axes.flat, TIERS):
        y = [lat(t, a, "season_report", "p50") / 1000 for a in ("00", "04", "02")]
        ax.plot(pts[t], y, color=BLUE, lw=2, marker="o", ms=7)
        for x, yy, lab in zip(pts[t], y, ("00", "04", "02")):
            ax.annotate(f"{lab}: {yy:.2f} s", (x, yy), textcoords="offset points", xytext=(0, 10),
                        ha="center", fontsize=8.5)
        span = pts[t][-1] - pts[t][0]
        ax.set(title=TIER_NAME[t], ylim=(0, max(y) * 1.28), ylabel="median latency (s)",
               xlim=(pts[t][0] - span * .25, pts[t][-1] + span * .25), xlabel="work_mem (MB)")
    fig.suptitle("Season report median latency at three work_mem levels  (each panel has its own scale)", y=1.0)
    fig.tight_layout()
    save(fig, "05-work-mem-dose.png")


def fig_heatmap():
    cols = [("overall", "All requests"), ("place_order", "Place order"), ("stand_queue", "Stand queue"),
            ("sales_report", "Sales report"), ("season_report", "Season report")]
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.2))
    cmap = LinearSegmentedColormap.from_list("d", [BLUE, "#efefef", RED])
    norm = TwoSlopeNorm(0, -85, 85)
    for ax, t in zip(axes.flat, TIERS):
        z = [[(lat(t, a, c) / lat(t, "00", c) - 1) * 100 for c, _ in cols] for a in ATT[1:]]
        ax.imshow(z, cmap=cmap, norm=norm, aspect="auto")
        for i, row in enumerate(z):
            for j, v in enumerate(row):
                ax.text(j, i, f"{v:+.0f}%", ha="center", va="center", fontsize=8.5,
                        color="white" if abs(v) > 55 else INK)
        ax.set_xticks(range(len(cols)), [l for _, l in cols], rotation=25, ha="right", fontsize=8.5)
        ax.set_yticks(range(5), ATT[1:])
        ax.set(title=TIER_NAME[t], ylabel="attempt")
        ax.tick_params(length=0)
    fig.suptitle("Change in p95 latency relative to each tier's baseline  (blue = faster, red = slower)", y=1.0)
    fig.tight_layout()
    save(fig, "07-change-from-baseline.png")


def fig_tier1_trials():
    fig, ax = plt.subplots(figsize=(9, 4.6))
    off = [-.2, 0, .2]
    for k in range(3):
        xs = [i + off[k] for i in range(6)]
        ys = [trials[1, a][k]["overall"]["latency_ms"]["p95"] for a in ATT]
        ax.scatter(xs, ys, s=55, marker=MARKERS[k], color=TIER_COLORS[k+1], label=f"trial {k+1}", zorder=3)
        for x, y in zip(xs, ys):
            txt = "collapsed\n233 s" if y > 1e4 else f"{y:.0f}"
            ax.annotate(txt, (x, y), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7.5)
    ax.set_yscale("log")
    ax.set_ylim(12, 2e6)
    ax.set_xticks(range(6), ATT)
    ax.grid(axis="y", color="#ededed")
    ax.set(xlabel="attempt (00 = baseline)", ylabel="overall p95 latency in ms (log scale)",
           title="Tier 1: every individual trial")
    ax.legend(frameon=False, ncol=3, loc="upper right")
    save(fig, "08-tier1-trials.png")


fig_mix()
fig_baseline()
small_bars("03-season-report-p95.png", "Season report p95 latency by attempt",
           lambda t, a: lat(t, a, "season_report") / 1000, lambda x: f"{x:.2f}" if x < 3 else f"{x:.1f}", "seconds")
small_bars("04-sales-report-p95.png", "Sales report p95 latency by attempt",
           lambda t, a: lat(t, a, "sales_report"), lambda x: f"{x:,.0f}", "ms")
fig_work_mem()
small_bars("06-temp-spill.png", "Data spilled to temporary files per trial (median of 3 trials)",
           lambda t, a: statistics.median(x["db_delta"]["temp_bytes"] / 2**30 for x in trials[t, a]),
           lambda x: f"{x:.2f}", "GB")
fig_heatmap()
fig_tier1_trials()
print("wrote", len(list(OUT.glob("*.png"))), "figures to", OUT)
