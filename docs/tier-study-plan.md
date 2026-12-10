# Tier study plan (Dec 5, 2026)

## Question
How does tuning the way PostgreSQL works change performance on machines of different sizes?
Working memory (`work_mem`) is a main variable of interest, with time on the y axis.

## Tiers: the machine, fixed within a tier
| Setting | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| CPU limit (cores worth) | 0.5 | 2 | 3 | 4 |
| Postgres memory cap | 384 MB | 1 GB | 3 GB | 8 GB |
| shared_buffers | 96 MB | 256 MB | 768 MB | 2 GB |
| effective_cache_size | 256 MB | 700 MB | 2 GB | 6 GB |
| maintenance_work_mem | 32 MB | 64 MB | 256 MB | 512 MB |
| max_parallel_workers | 1 | 2 | 3 | 4 |

Data is generator scale 2.0: about 2.0M orders, 5.0M lines, 8.0M history rows, 1.3 GB.
That is larger than the Tier 1 and Tier 2 caps. Tier 4 uses about a quarter of the PC.

## Knobs: starting values per tier (what gets tuned)
| Knob | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
|---|---|---|---|---|
| work_mem | 1MB | 4MB | 8MB | 16MB |
| random_page_cost | 4 | 2 | 1.5 | 1.1 |
| effective_io_concurrency | 1 | 50 | 100 | 200 |
| max_parallel_workers_per_gather | 0 | 1 | 2 | 2 |
| wal_buffers | 3MB | 8MB | 16MB | 64MB |
| max_wal_size | 512MB | 1GB | 2GB | 4GB |
| checkpoint_timeout | 5min | 5min | 10min | 15min |
| checkpoint_completion_target | 0.5 | 0.7 | 0.8 | 0.9 |
| autovacuum_vacuum_scale_factor | 0.2 | 0.15 | 0.1 | 0.05 |
| bgwriter_lru_maxpages | 50 | 100 | 200 | 400 |

These are proposed starting profiles, not measured optima. Because both the machine and the
knobs differ between tiers, a gap between tiers reflects the whole profile, not hardware alone.

### Why each knob steps this way
| Knob | Reasoning |
|---|---|
| work_mem | Bigger machines have more memory to spare for sorts and hashes |
| random_page_cost | Plans as if storage were slow at the bottom and SSD at the top |
| effective_io_concurrency | More simultaneous disk requests on bigger tiers |
| max_parallel_workers_per_gather | No parallel queries on half a core |
| wal_buffers | More room to buffer writes |
| max_wal_size | Fewer checkpoints forced by heavy writing |
| checkpoint_timeout | Less frequent scheduled checkpoints |
| checkpoint_completion_target | Checkpoint writes spread over more of the interval |
| autovacuum_vacuum_scale_factor | Dead rows cleaned up sooner |
| bgwriter_lru_maxpages | More background writing |

`random_page_cost` only changes what the planner assumes. It does not slow the real disk.

### Reading comparisons
- Within a tier, compare each attempt with that tier's `00-default`.
- Between tiers, the machine and the knobs both differ.
- To credit a change to `work_mem`, make some attempts in each tier that vary only `work_mem`.
- For the checkpoint knobs on Tiers 3 and 4, use longer runs (for example `--duration 1200`)
  and rerun that tier's default at the same length. Save the earlier default results first,
  because the force option overwrites them.

## Method
1. Run each tier's `00-default` first. It is that tier's control.
2. Make 8 attempts per tier, one after another, each chosen from the results so far.
3. Every attempt file lists all 10 knobs. Review each one, and state a prediction and a reason
   before running. `run_tier.py` refuses to run if either is blank.
4. Each configuration runs 3 trials from an identical data snapshot, 120 s warm-up and
   300 s measured, at the same load level (1x, the default; do not pass `--load`) and the same
   transaction mix (`DEFAULT_MIX` in `loadgen/workload.py`, report weights halved on Dec 9).
5. When an attempt changes several knobs, credit the result to the combination. To credit one
   knob, change only that knob from an earlier attempt.

## Size
4 tiers x 9 configurations x 3 trials = 108 trials, roughly 13 hours or more at one load level.

## Final report
Default performance per tier; each tier's path across 8 attempts; time against work_mem;
wrong predictions explained with query plans; best configuration per tier.

## Open points
- Resolved Dec 9: Tier 1 could not keep up at 1x with the original mix (see Status as of Dec 9). The
  report query weights were halved instead of lowering the load, so every tier still runs 1x.
- A 300 s window may see no timed checkpoint on Tiers 3 and 4 (10 and 15 min timeouts).
  Use a longer duration (and rerun the comparison run to match) when testing checkpoints.
- season_report is rare (0.1% weight since Dec 9, about 17 requests per trial), so read its p95 with care.
- More work_mem is not automatically faster. In a short cloud test, season_report took about
  1.5 s at 4MB and 2.5 s at 128MB with no spill. That was a different machine: retest.
- The course description also asks for index and query experiments. Confirm with the
  instructor whether this study replaces them.
- Confirm the final deadline (Dec 4 in the course description, Dec 10 in the proposal).

## Status as of Dec 5
Tested in a cloud Linux sandbox with Postgres 16:
- Scale 2.0 data loaded with all consistency checks at 0 (1,292 MB snapshot).
- All four tier configurations applied and their settings verified, with the service manager
  and the CPU and memory limits faked.
- A short benchmark and the report script ran, using earlier shared knob values and before the
  season_report weight went from 0.1 to 0.2. No benchmark has run with the per-tier values.

Not yet tested: WSL setup, the real CPU and memory caps, and `run_tier.py` driving WSL from
Windows. The smoke tests in `docs/pc-setup.md` cover these.

Next: set up the PC, smoke test, then run each tier's default.

## Status as of Dec 9

Done on the PC: WSL2 and Postgres 16 set up, scale 2.0 data loaded (2,000,892 orders, all
consistency checks 0), snapshot `concessions_golden` saved (1,292 MB), all four tiers applied and
verified with real CPU and memory caps.

Smoke test at 1x with the original mix (one short trial each):

| Tier | Result |
|---|---|
| 4, 3, 2 | OK: about 56 tx/s against a 55.7 target, 0 errors, client lag p99 0.1 ms |
| 1 | Failed: requests piled up past 3,500, then the out-of-memory killer stopped Postgres |

Tier 1 also failed at 0.75x and held at 0.5x for a full 7 minute run. Decision: halve the three
report weights (`stand_queue`, `sales_report`, `season_report`) and keep 1x for every tier, so the
tiers are compared on the real fan load. Details and numbers are in `docs/workload-design.md`,
"Changed Dec 9". Two lessons for running: an out-of-memory kill leaves the Postgres service stuck
(recovery steps are in `docs/pc-setup.md`), and a short test can look healthy before a slow pile-up
begins, so validate a tier with a full length run.

Next: one full-length Tier 1 run at 1x with the new mix (no pile-up, no OOM line in the Postgres
log), then the real `00-default` runs for tiers 4, 3, 2, 1.

## How the code works
| Code | What happens under the hood |
|---|---|
| `scripts/wsl_bootstrap.sh` | Installs Postgres 16 in Ubuntu and moves it to port 5433 |
| `scripts/wsl_apply.py` | Writes tier and knob files into `conf.d`, sets CPU and memory caps through systemd, clears `ALTER SYSTEM` overrides and the file cache, restarts, verifies live values |
| `run_tier.py` | Runs on Windows: checks the prediction is filled in, applies the tier through WSL, then runs the benchmark |
| `loadgen/bench.py` | Restores identical data for each trial, warms up, measures, saves results |
| `loadgen/workload.py` | The simulated app and its SQL, including the memory-heavy `season_report` |
| `report/collect.py` | Gathers all runs into one CSV and charts |
| `db/setup.py` | Creates the role, database and schema; never touches server settings |
