# Concessions DB: Workload Simulation and Performance Tuning

CS 374 Honors Option. A transactional PostgreSQL database for JMU Bridgeforth Stadium
concessions (walk-up and mobile orders), driven by a simulated concurrent workload and
tuned through documented experiments.

**Status:** Baselines and attempts 01 to 03 are done for all four tiers at 1x. Tier 1 is unstable at
baseline and is recorded as a finding. Tuning follows a ceiling rule (`docs/tier-study-plan.md`,
which has the results and findings). Next: attempt 04 (`work_mem` halfway with `wal_buffers`), then
05 (every knob at its ceiling).

- Plan: `docs/tier-study-plan.md`
- Setup and how to run: `docs/pc-setup.md`
- Each tier has its own starting knobs in `attempts/tierN/00-default.conf`

## Layout

| Path | Purpose |
|---|---|
| `tiers/` | Machine limits and fixed settings for each of the 4 tiers |
| `attempts/tierN/` | One file per configuration: the 10 knobs plus prediction and reasoning |
| `run_tier.py` | Apply a tier and attempt, then benchmark it (run on Windows) |
| `scripts/` | WSL setup and the script that applies and verifies a tier |
| `db/`, `datagen/` | Schema and synthetic data generator |
| `loadgen/` | Open-loop load generator and benchmark harness |
| `report/collect.py` | Results table (CSV) and charts |
| `results/tiers/` | Tier study results |

## How a run works

`run_tier.py` has Ubuntu write the tier settings and knobs into Postgres's `conf.d` folder,
cap CPU and memory through systemd, flush the file cache, restart, and verify the live values.
Then `loadgen/bench.py` on Windows restores the same data snapshot for each trial, warms up,
sends requests on a random schedule with a fixed seed, and records latency percentiles, query
statistics, temp file use and query plans.
