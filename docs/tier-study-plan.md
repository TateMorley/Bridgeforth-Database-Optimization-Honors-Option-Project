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

## Tuning ceiling rule (Dec 10)

The tiers have to stay different machines, so tuning may close only part of the gap to the next
tier. A knob may be tuned at most 66% of the way from its own starting value to the next tier's
starting value:

    ceiling = own start + 0.66 x (next tier's start - own start)

Example: a knob that starts at 100 on one tier and 200 on the next can be tuned to at most 166.

How the rule is applied:
- "Next tier" means the next larger tier's `00-default` value, not whatever that tier is tuned to.
- Tier 4 has no next tier, so its ceiling reuses the Tier 3 to Tier 4 step. This is an assumption
  of this study; change it here if the instructor prefers another rule.
- If the next tier starts at the same value, the knob has no room on this tier.
- Whole number knobs round down, so they never pass the ceiling.
- The rule limits moves toward the next tier. Weakening a knob is allowed, for example as a control.
- It applies to each knob on its own. The machine in `tiers/tierN.json` is never tuned.

| Knob | Tier 1: start to ceiling | Tier 2 | Tier 3 | Tier 4 (extrapolated) |
|---|---|---|---|---|
| work_mem | 1MB to 2.98MB | 4MB to 6.64MB | 8MB to 13.3MB | 16MB to 21.3MB |
| random_page_cost | 4 to 2.68 | 2 to 1.67 | 1.5 to 1.24 | 1.1 to 0.836 |
| effective_io_concurrency | 1 to 33 | 50 to 83 | 100 to 166 | 200 to 266 |
| max_parallel_workers_per_gather | 0 (no room) | 1 (no room) | 2 (no room) | 2 (no room) |
| wal_buffers | 3MB to 6.3MB | 8MB to 13.3MB | 16MB to 47.7MB | 64MB to 95.7MB |
| max_wal_size | 512MB to 850MB | 1.00GB to 1.66GB | 2.00GB to 3.32GB | 4.00GB to 5.32GB |
| checkpoint_timeout | 5min (no room) | 5min to 8.3min | 10min to 13.3min | 15min to 18.3min |
| checkpoint_completion_target | 0.5 to 0.632 | 0.7 to 0.766 | 0.8 to 0.866 | 0.9 to 0.966 |
| autovacuum_vacuum_scale_factor | 0.2 to 0.167 | 0.15 to 0.117 | 0.1 to 0.067 | 0.05 to 0.017 |
| bgwriter_lru_maxpages | 50 to 83 | 100 to 166 | 200 to 332 | 400 to 532 |

What this means for this workload:
- `max_parallel_workers_per_gather` has no room on any tier, so parallelism is not a tuning knob here.
- `work_mem` can only partly fix the `season_report` spill. In the baseline plans its sort needs about
  19 MB per process on Tiers 4 and 3 and about 57 MB on Tiers 2 and 1. Tier 4's ceiling (21.3MB) may
  just clear it, but in-memory sorting usually needs more room than the on-disk size, so that is a
  prediction to test. Tiers 3, 2 and 1 cannot clear it under the rule, so how much of the spill each
  one recovers is itself a result.

## Experiment design (Dec 10): two knobs, 2x2

The original plan of 8 attempts per tier (108 trials, about 13 hours) is replaced by a small
factorial design on two knobs per tier, so each comparison changes as little as possible without
needing a huge number of runs.

| Attempt | File | Change from `00-default` |
|---|---|---|
| 00 | `00-default` | none (baseline, done) |
| 01 | `01-working_mem-random_page_cost` | A and B together (done on all tiers, Dec 10) |
| 02 | `02-work_mem` | knob A only (planned) |
| 03 | `03-random_page_cost` | knob B only (planned) |

- Knob A is `work_mem`, the main variable of the study. Knob B is `random_page_cost` (tentative).
  `max_parallel_workers_per_gather`, the first choice for B, has no room under the ceiling rule.
  B is expected to do little on the cached tiers, so a no-change result is a legitimate finding.
  Tiers 2 and 1 read the most from disk and are where it is most likely to matter.
- Values sit at the ceiling or just inside it:

| Tier | work_mem | random_page_cost |
|---|---|---|
| 1 | 3000kB | 2.7 |
| 2 | 6700kB | 1.7 |
| 3 | 13500kB | 1.25 |
| 4 | 21700kB | 0.85 |

- Compare 01, 02 and 03 each against `00-default`, and 01 against 02 and 03. If 01 is not about the
  sum of 02 and 03, that is an interaction. Attempt 01 was run first, as the combined change, so 02
  and 03 are the single-knob controls that let a result be credited to one knob.
- Everything else stays fixed: 1x load, the Dec 9 mix, 3 trials of 120 s warm-up and 300 s measured.
- Tier 1 runs last and attended, and is judged first on how many of its 3 trials survive.
- Optional 04: a second `work_mem` level per tier, halfway between the start and the ceiling, so the
  time against `work_mem` line has three points.
- Cost: about 25 minutes per configuration per tier. Attempt 01 took about 100 minutes for four tiers.
  Attempts 02 and 03 on Tiers 4 and 2 are about 100 minutes more.

## Method
1. Run each tier's `00-default` first. It is that tier's control.
2. Run the three attempts per tier from Experiment design (01, 02, 03), one after another. Every
   knob value must be inside that tier's ceiling.
3. Every attempt file lists all 10 knobs. Review each one, and state a prediction and a reason
   before running. `run_tier.py` refuses to run if either is blank.
4. Each configuration runs 3 trials from an identical data snapshot, 120 s warm-up and
   300 s measured, at the same load level (1x, the default; do not pass `--load`) and the same
   transaction mix (`DEFAULT_MIX` in `loadgen/workload.py`, report weights halved on Dec 9).
5. When an attempt changes several knobs, credit the result to the combination. To credit one
   knob, change only that knob from an earlier attempt.

## Size
4 tiers x 4 configurations x 3 trials = 48 trials. 24 are done (baselines and attempt 01), so 24 remain
if attempts 02 and 03 run on every tier: about 3.3 hours at one load level.

## Final report
Default performance per tier; the 2x2 results per tier (each knob alone and together, and any
interaction); time against work_mem; wrong predictions explained with query plans; how far each
tier moved toward the next one under the ceiling rule.

## Open points
- Resolved Dec 9: Tier 1 could not keep up at 1x with the original mix (see Status as of Dec 9). The
  report query weights were halved instead of lowering the load, so every tier still runs 1x.
- Dec 10: the plan of 8 attempts per tier was cut to a 2x2 on two knobs, for time. Say so in the
  report and confirm with the instructor.
- Dec 11: attempt 01 changed both knobs, so results cannot yet be credited to one knob. Sessions
  also drifted about 12% between the baselines and attempt 01 (see Status as of Dec 11).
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

## Status as of Dec 10

Baselines (`00-default`, 3 trials each, 1x load, Dec 9 mix) are done.

| Tier | Overall p95 | Overall p99 | Stability |
|---|---|---|---|
| 4 | 3.6 ms | 36 ms | 3%, stable |
| 3 | 3.6 ms | 37 ms | 4%, stable |
| 2 | 3.7 ms | 47 ms | 8%, stable |
| 1 | not meaningful | not meaningful | NOT stable |

Tier 1 finding: trials 1 and 3 ran cleanly (55.0 and 55.1 tx/s, 0 errors). Trial 2 collapsed: 43.2
tx/s, 45 errors, 3,214 timeouts and 3,341 requests shed. At 1x with this mix Tier 1 is at its edge
and survives about two trials in three. The baseline was kept as run, not rerun, and is reported as
a finding. Tier 1 attempts are judged on how many trials survive before medians.

Where the time goes (baseline plans): the heavy queries are table scans that run almost entirely from
cache on Tiers 4 and 3 (99.9% and 98% buffer hits; 69% on Tier 2, 44% on Tier 1). `season_report` is
the only query that spills to temp files. Temp file I/O is roughly 5% of its time on Tiers 4 and 3,
28% on Tier 2 and 57% on Tier 1 (one captured plan each), so a `work_mem` gain should grow as the
machine shrinks.

Decisions: the tuning ceiling rule and the 2x2 design above.

Next: create attempts 01 to 03 for Tiers 4, 3 and 2 with predictions written first, then Tier 1.

## Status as of Dec 11

Attempt 01 (`01-working_mem-random_page_cost`: `work_mem` and `random_page_cost` changed together,
each at its ceiling) is done on all four tiers, 3 trials each, 1x load. No errors or timeouts on any
tier, and all 3 Tier 1 trials survived. Medians against each tier's `00-default`:

| Tier | Overall p95 | Overall p99 | season_report p95 | sales_report p95 |
|---|---|---|---|---|
| 4 | 3.63 to 3.54 ms | 36.4 to 35.3 ms | 587 to 976 ms (+66%) | 60 to 60 ms |
| 3 | 3.55 to 3.38 ms | 36.6 to 35.4 ms | 628 to 589 ms | 79 to 74 ms |
| 2 | 3.72 to 3.51 ms | 46.6 to 47.1 ms | 1,603 to 1,212 ms (-24%) | 201 to 88 ms (-56%) |
| 1 | 73.7 to 33.6 ms | 638 to 231 ms | 23,366 to 6,405 ms (-73%) | 11,910 to 2,307 ms (-81%) |

Predictions against results:

| Tier | Prediction | Result |
|---|---|---|
| 4 | Spill falls by more than half, season_report 3 to 6% faster | Wrong. Spill unchanged (7,164 to 7,163 temp pages) and season_report 66% slower |
| 3 | Spill unchanged, nothing moves | Right. Same plans, same spill |
| 2 | Hash batches 8 to 4, temp bytes down 10 to 15%, season_report about 5% faster, random_page_cost does nothing | Batches right. Temp writes fell 28% and season_report 24%, both larger than predicted. random_page_cost did matter (below) |
| 1 | Negligible change, 2 of 3 trials survive | Wrong. Hash batches 32 to 8, season_report 73% faster, 3 of 3 survived |

What the plans show:
- Tier 4: the season_report plan changed from a parallel plan (Parallel Hash Join, three sorts of
  about 19 MB each, 710 ms) to a serial one (Hash Join, one 57 MB sort, 1,282 ms). The join's hash
  table is about 40 MB. A serial hash is limited to `work_mem` times `hash_mem_multiplier`, so at
  16MB (32MB limit) the serial plan needed batches, and at 21.7MB (43.4MB limit) it fits in one. This
  is the likely cause, but it was not isolated. The total temp spill is the same either way, because
  an external sort writes its whole input unless it fits in memory. So raising a knob to its ceiling
  made this tier slower.
- Tier 3: 13.5MB is below the 19 MB the sort needs and the hash does not fit a serial plan, so the
  plans are identical to the baseline. This is the clean null for `work_mem`.
- Tier 2: hash batches fell from 8 to 4 and the sort's temp writes about halved (a single merge
  pass instead of two, probably). Separately, sales_report switched from scanning all of
  `order_items` to an index nested loop (222k buffer hits instead of a full scan), which is the
  `random_page_cost` change from 2 to 1.7.
- Tier 1: season_report hash batches fell from 32 to 8 and sales_report's hash join went from 2
  batches to 1 (its temp I/O disappeared).

Caveats:
- The two knobs changed together, so the Tier 4 and Tier 2 plan changes are attributed from the
  plans and cost estimates, not from single-knob runs.
- Drift between sessions: browse_menu and check_order_status touch neither knob, yet their p95 fell
  12 to 14% on Tiers 4, 3 and 2. The baselines ran about 20 hours before attempt 01. Read changes
  under about 12% as noise, including Tier 3's overall p95 and Tier 2's overall p95.
- Tier 1 was bistable at baseline (one of three trials collapsed). Three clean trials now is
  encouraging but could partly be drift, and overall p95 still ranged from 21 to 58 ms between
  trials (Stability 110%, NOT stable).
- The out-of-memory log check was not read when these notes were written.

Next: run `work_mem` alone and `random_page_cost` alone on Tiers 4 and 2 (the two surprises), then
the same on Tiers 3 and 1 if time allows. Rerun a baseline in the same session if drift matters.

## How the code works
| Code | What happens under the hood |
|---|---|
| `scripts/wsl_bootstrap.sh` | Installs Postgres 16 in Ubuntu and moves it to port 5433 |
| `scripts/wsl_apply.py` | Writes tier and knob files into `conf.d`, sets CPU and memory caps through systemd, clears `ALTER SYSTEM` overrides and the file cache, restarts, verifies live values |
| `scripts/run_attempt.py` | Runs one attempt across several tiers in turn: preflight checks, calls `run_tier.py` per tier, checks the Postgres log for memory kills, then rebuilds the report |
| `run_tier.py` | Runs on Windows: checks the prediction is filled in, applies the tier through WSL, then runs the benchmark |
| `loadgen/bench.py` | Restores identical data for each trial, warms up, measures, saves results |
| `loadgen/workload.py` | The simulated app and its SQL, including the memory-heavy `season_report` |
| `report/collect.py` | Gathers all runs into one CSV and charts |
| `db/setup.py` | Creates the role, database and schema; never touches server settings |
