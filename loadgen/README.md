# loadgen: load generator and benchmark harness

Drives the concessions database with the workload in `docs/workload-design.md` and records
results you can compare across experiments.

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

## One-time setup

> For the tier study, follow `docs/pc-setup.md` instead. The steps below describe the earlier
> single-machine setup.

PostgreSQL 16 must be installed locally and set up with `python db/setup.py` (see the
project README).

```bash
pip install -r loadgen/requirements.txt
python datagen/generate.py --scale 1.0 --truncate   # ~30-40 s, loads history into "concessions"
python loadgen/prepare.py                            # ~5 s, creates snapshot "concessions_golden"
```

Re-run both whenever you reload data. You never need to run `prepare.py` between experiments.

## Run the baseline

```bash
python loadgen/bench.py --name baseline --load 1,10
```

Defaults: 5 trials per load level, 60 s warm-up (discarded) + 300 s measured. That is about
30 minutes per load level, so `--load 1,10` takes about an hour. Do not use the laptop while it
runs. For a quick check that everything works, use `--trials 2 --warmup 10 --duration 30`.

Output in `results/baseline/`:

| File | Contents |
|---|---|
| `summary.md` | The table to read: p50/p95/p99 per transaction, median across trials [min-max] |
| `summary.json` | Same numbers, machine-readable (compare.py uses this) |
| `plans.txt` | Query plans for every workload query |
| `run.json` | Exact command, git commit, Postgres version and non-default settings, host |
| `load-1x/trial-N/summary.json` | One trial: percentiles, outcomes, errors, database and table stats |
| `load-1x/trial-N/pg_stat_statements.json` | Top 30 statements by total time during the measured window |
| `load-1x/trial-N/requests.csv.gz` | Every request with its timestamps (skip with `--no-raw`) |

The summary ends with a **stability** line: how much overall p95 moved between trials. Under
15% is good enough to tune against. If it is higher, fix the environment first (close other
programs, plug in the laptop, rerun).

## Run an experiment

1. Copy `docs/experiments/TEMPLATE.md`, write the hypothesis and prediction, commit it.
2. Put the change in a SQL file under `experiments/`, for example `experiments/exp01.sql`.
3. Run with the same load levels as the baseline:

```bash
python loadgen/bench.py --name exp01-short-name --load 1,10 --apply experiments/exp01.sql
python loadgen/compare.py results/baseline results/exp01-short-name
```

`--apply` runs the SQL on the fresh copy before each trial, then `ANALYZE`. The snapshot is
never modified, so the baseline stays reproducible. You can pass `--apply` more than once to
stack changes.

Kinds of change and how to make them:

| Change | How |
|---|---|
| Index, statistics, constraint, materialized view | SQL file + `--apply` |
| Query rewrite | Edit the query in `workload.py`, commit, run under a new `--name` |
| Planted pathology | `--plant n_plus_one`, `--plant type_mismatch`, `--plant function_on_column` |
| Skew sweep | `--s-item 0`, `--s-item 0.6`, ... (also `--s-stand`, `--s-customer`) |
| Transaction mix | `--mix place_order=20,browse_menu=35` |
| Connection pool size | `--pool 10` vs `--pool 40` |
| Postgres setting | Edit `postgres/postgresql.conf`, restart Postgres, run under a new name. `run.json` records the settings that were live. |

### Reading compare.py

`better` means every experiment trial beat every baseline trial. `within noise` means the
ranges overlap, so you cannot claim a difference. This is the "beats run-to-run wobble" rule
from the design doc, applied automatically.

## How the measurement works

**Load levels.** `--load 1` is the real halftime order rate (15,000 orders in 30 minutes,
about 8.3 orders/s). Other transactions arrive in proportion to the mix, so 1x is about 55.6
transactions/s in total. `--load 10` is ten times that.

**Open loop.** The schedule of when each request starts is drawn in advance from random
(exponential) gaps. It does not wait for earlier requests to finish. If the database stalls,
requests keep arriving and queue up, just like fans would.

**Four timestamps per request.** `intended` (when it was scheduled), `launched` (when the
Python task actually started), `started` (when it got a connection), `ended`.

- **latency** = ended - intended. This is what the tables report. It includes waiting for a
  connection, so it shows what a fan would feel.
- **service** = ended - started. This is what a closed-loop tester would report. The tables
  show `service p99` next to latency so you can see coordinated omission directly: under heavy
  load, service time stays small while real latency explodes.
- **client lag** = launched - intended. This should stay near zero. If the summary warns that
  client lag p99 is over 20 ms, the Python load generator is struggling to keep up and that
  load level is not trustworthy.

**Outcomes.** `ok`, `out_of_stock` (a place_order or restock that rolled back cleanly
because inventory was short), `noop` (nothing to do, for example no open orders), `error`,
`shed` (more than `--max-inflight` requests were already waiting, so it was not sent), and
`timeout` (still running 30 s after the run ended).

## The live game

`prepare.py` adds game "Live benchmark game", sets every stand's finished stock to 5,000 and
raw stock to 10 million, and seeds 1,500 open orders across stands (Zipf, so busy stands have
longer queues). During a run:

- `place_order` decrements finished stock row by row (in item_id order, so no deadlocks),
  inserts the order and its lines, and rolls back as `out_of_stock` if any line is short.
- `advance_order_status` takes the oldest open order at a stand and moves it one step
  (placed, preparing, ready, picked_up; 2% cancelled). The status triggers write history.
- `check_order_status` polls a recently placed mobile order (recency-weighted).
- `restock` locks the raw ingredient rows for one item in a fixed order, consumes them, and
  adds 40 finished units.
- `stand_queue`, `browse_menu` and `sales_report` are reads (sales_report uses a random
  historical game).

## Hardware tracking

Every `run.json` and `summary.md` records the CPU model, logical cores, RAM, OS, Python
version, Postgres version, and every non-default Postgres setting. Run the baseline and all
experiments on the same PC, plugged in, with other programs closed.

## Known limits

- **Windows timer resolution.** On Windows, asyncio sleeps can overshoot by up to ~15 ms, which
  would show up as client lag and inflate every latency. Check `client lag p99` in the 1x
  baseline: it should be a few ms. If it sits around 15 ms, the Windows timer is the cause;
  tell me and I'll switch the scheduler to a high-resolution wait.

- **One Python process tops out around 2,500 to 3,000 tx/s** (about 0.35 ms of client CPU per
  request), which is roughly 45x to 50x load. Watch for the client-lag warning. Above that,
  the load generator would need to run as several processes.
- **The default mix does not let kitchens keep up.** Each order needs three
  `advance_order_status` calls, but advances are 10% of traffic versus 15% for new orders, so
  at 1x about 8.3 orders/s arrive and only about 1.9/s finish. Open orders grow by roughly
  6 per second (about 2,300 over a 6-minute trial, on top of the 1,500 seeded). That makes
  `stand_queue` scan a slowly growing set. It is a property of the mix in the design doc,
  worth either stating in the report or changing with `--mix`.

## Added Dec 5: season_report

An eighth transaction (weight 0.2) totals spending per mobile customer across all history.
It groups and sorts millions of rows so that `work_mem` has a measurable effect.
