# loadgen: load generator and benchmark harness

Drives the concessions database with the workload in `docs/workload-design.md`. For the
four-tier study, `run_tier.py` calls `bench.py` for you; see `docs/pc-setup.md`.

## Files

| File | What it does |
|---|---|
| `workload.py` | The simulated app: the 8 transactions and every SQL statement they send. Planted pathologies live here too. |
| `engine.py` | Open-loop scheduler: random (Poisson) arrivals at a target rate, a connection pool, four timestamps per request. |
| `prepare.py` | Adds a game in progress (stocked inventory, 1,500 open orders) and saves a snapshot database. |
| `bench.py` | The harness: restore snapshot, apply changes, warm up, measure, repeat, summarize. |
| `stats.py` | Percentiles per trial; median and range across trials. |
| `explain.py` | `EXPLAIN (ANALYZE, BUFFERS)` of every workload query. bench.py runs it automatically. |
| `compare.py` | Before/after table between two runs, with a noise-aware verdict. |

## Running bench.py directly

```bash
python loadgen/bench.py --name my-run --dsn postgresql://concessions:concessions@127.0.0.1:5433/concessions
```

Defaults: 5 trials, 60 s warm-up (discarded) + 300 s measured. Names must be new; `--force`
overwrites. Useful options: `--load 1,10` (multiples of real halftime load), `--trials`,
`--warmup`, `--duration`, `--pool`, `--no-raw` (skip the per-request CSV), `--apply file.sql`
(run SQL on each fresh copy), `--plant n_plus_one|type_mismatch|function_on_column`,
`--s-item/--s-stand/--s-customer` (skew), `--mix place_order=20,browse_menu=35`.

## What a run saves in `results/<name>/`

| File | Contents |
|---|---|
| `summary.md` | p50/p95/p99 per transaction, median across trials [min-max], stability line, warnings |
| `summary.json` | Same numbers, machine-readable (compare.py and report/collect.py use this) |
| `plans.txt` | Query plans for every workload query |
| `run.json` | Exact command, git commit, Postgres version and non-default settings, host |
| `load-1x/trial-N/summary.json` | One trial: percentiles, outcomes, errors, database and table stats |
| `load-1x/trial-N/pg_stat_statements.json` | Top 30 statements by total time during the measured window |
| `load-1x/trial-N/requests.csv.gz` | Every request with its timestamps |

Stability: the summary reports how much overall p95 moved between trials. Under 15% is good
enough to compare against.

## compare.py

```bash
python loadgen/compare.py results/tiers/tier4-00-default results/tiers/tier4-01-name
```

A change is "better" only if every trial of the new run beat every trial of the old one.
Overlapping ranges are reported as "within noise".
