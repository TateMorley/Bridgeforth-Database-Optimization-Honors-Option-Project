# Concessions DB: Workload Simulation and Performance Tuning

CS 374 Honors Option by Tate Morley. A PostgreSQL database for food and drink concessions at JMU's
Bridgeforth Stadium, driven by a simulated game day workload and tuned through documented experiments.

## [Read the full report](report/report-draft.md)

## What it measures

How much tuning PostgreSQL's server settings changes performance, and whether the answer depends on
the size of the machine. Four machine sizes (tiers) each ran six configurations, three trials per
configuration, against the same 1.3 GB dataset and the same halftime request rate. Latency is
reported in percentiles (p50, p95, p99).

## Headline findings

p95 latency at each tier's baseline against a tuned configuration (median of 3 trials).

| Tier | Query | Baseline | Tuned | Change | Configuration |
| :- | :- | -: | -: | -: | :- |
| 1 (0.5 core, 384 MB) | Sales report | 11.9 s | 2.3 s | 81% faster | Attempt 01: `work_mem`, `random_page_cost` |
| 1 (0.5 core, 384 MB) | Season report | 23.4 s | 6.4 s | 73% faster (see note) | Attempt 01: `work_mem`, `random_page_cost` |
| 2 (2 cores, 1 GB) | Sales report | 201 ms | 84 ms | 58% faster | Attempt 03: includes lower `random_page_cost` |
| 3 (3 cores, 3 GB) | Season report | 628 ms | 589 ms | within noise | Attempt 01 |
| 4 (4 cores, 8 GB) | Season report | 587 ms | 976 ms | 66% **slower** | Attempt 01: `work_mem` raised to 21.7 MB |


The main takeaways:

* Tuning helped most on the most constrained machine and did little or nothing on the larger ones.
* `work_mem` and `random_page_cost` accounted for every clear effect. The other settings tested showed
  no measurable effect on this workload.
* Turning every setting up at once was no better than changing those two.
* Overall p95 on Tiers 2 to 4 stayed between 3.4 and 3.7 ms, which hid large changes in specific queries.

### A query plan comparison

More memory made the season report slower on Tier 4, because it changed which plan PostgreSQL chose.
At 21.7 MB of `work_mem` the join's hash table fit in memory, so the planner dropped its parallel plan.

| | `work_mem` = 16 MB | `work_mem` = 21.7 MB |
| :- | :- | :- |
| Join | Parallel hash join | Serial hash join |
| Sort | Three processes, about 19 MB each | One process, 57 MB |
| Time in captured plan | 710 ms | 1,282 ms |

## Schema

![Database schema](report/figures/00-schema.png)

## Layout

| Path | Purpose |
| :- | :- |
| `db/`, `datagen/` | Schema, migrations and synthetic data generator |
| `loadgen/` | Open loop load generator and benchmark harness |
| `tiers/` | Machine limits and fixed settings for each of the 4 tiers |
| `attempts/tierN/` | One file per configuration: the 10 knobs, plus the prediction and reasoning written before the run |
| `run_tier.py`, `scripts/` | Apply a tier and attempt, then benchmark it |
| `results/tiers/` | Raw results of every experiment, including query plans |
| `report/` | The report, its figures and the scripts that generate them |
| `docs/` | [Workload design](docs/workload-design.md) and [tier study plan](docs/tier-study-plan.md) |

## How to reproduce

Requires Windows with WSL2 (Ubuntu 24.04) and Python 3.11 or newer. PostgreSQL 16 runs inside Ubuntu so
each tier's CPU and memory can be capped, and the load generator runs on Windows, outside those caps.

1. In Ubuntu, from the repo folder, install PostgreSQL and apply Tier 4 for loading the data:
   ```bash
   sudo bash scripts/wsl_bootstrap.sh
   sudo python3 scripts/wsl_apply.py --tier 4 --attempt attempts/tier4/00-default.conf
   ```
2. In PowerShell, from the repo folder, create the database, load it and save the snapshot
   (replace `YOUR_POSTGRES_ADMIN_PASSWORD`):
   ```powershell
   python -m pip install -r loadgen/requirements.txt -r datagen/requirements.txt
   python db/setup.py --admin-password YOUR_POSTGRES_ADMIN_PASSWORD
   $db = "postgresql://concessions:concessions@127.0.0.1:5433/concessions"
   python datagen/generate.py --dsn $db --scale 2.0 --truncate
   python loadgen/prepare.py --dsn $db
   ```
3. Run any configuration. Each takes about 25 minutes (3 trials of 2 minutes warm-up and 5 minutes measured):
   ```powershell
   python run_tier.py --tier 4 --attempt 00-default
   ```
   Configuration names are the file names in `attempts/tierN/`. Add `--force` to overwrite the committed results.
4. Rebuild the results table and figures (needs matplotlib, and Graphviz for the schema diagram):
   ```powershell
   python report/collect.py
   python report/make_figures.py
   python report/make_schema_diagram.py
   ```

## How a run works

`run_tier.py` has Ubuntu write the tier settings and knobs into Postgres's `conf.d` folder, cap CPU and
memory through systemd, flush the file cache, restart, and verify the live values. Then `loadgen/bench.py`
on Windows restores the same data snapshot for each trial, warms up, sends requests on a random schedule
with a fixed seed, and records latency percentiles, query statistics, temp file use and query plans.
