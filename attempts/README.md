# Attempts

Each attempt is one configuration of the 10 tuned knobs, run on all four tiers (3 trials each). Every file in
`tierN/` lists all 10 knobs plus the `# prediction:` and `# reasoning:` written before the run. Values below are
what the attempt changed from that tier's `00-default.conf`; every other knob keeps its baseline value. Each
value stays inside the 66% ceiling in [`docs/tier-study-plan.md`](../docs/tier-study-plan.md).

## What each attempt changed

| Attempt | File name | Starts from | Knobs changed |
| :- | :- | :- | :- |
| 00 | `00-default.conf` | none | None (baseline) |
| 01 | `01-working_mem-random_page_cost.conf` | 00 | `work_mem`, `random_page_cost` |
| 02 | `02-work_mem-checkpoint_completion_target.conf` | 00 | `work_mem`, `checkpoint_completion_target` |
| 03 | `03-bgwriter_lru_maxpages-effective_io_concurrency.conf` | 01 | `work_mem`, `random_page_cost`, `effective_io_concurrency`, `bgwriter_lru_maxpages` |
| 04 | `04-working_mem-wal_buffers.conf` | 00 | `work_mem`, `wal_buffers` |
| 05 | `05-all_values_maxed.conf` | 00 | `work_mem`, `random_page_cost`, `effective_io_concurrency`, `wal_buffers`, `max_wal_size`, `checkpoint_timeout`, `checkpoint_completion_target`, `autovacuum_vacuum_scale_factor`, `bgwriter_lru_maxpages` |

Attempt 03 starts from 01, so it also keeps 01's `work_mem` and `random_page_cost`. Attempt 05 sets every knob
that has room to move; `max_parallel_workers_per_gather` has none on any tier, and Tier 1's `checkpoint_timeout`
has none either.

## Attempts by tier

Each cell lists the values changed from that tier's baseline as `baseline to new`. Attempt 03 shows 01's values too,
since it inherits them.

| Tier | 00 | 01 | 02 | 03 | 04 | 05 |
| :- | :- | :- | :- | :- | :- | :- |
| 1 (0.5 core, 384 MB) | Baseline | `work_mem`: 1MB to 3000kB<br>`random_page_cost`: 4 to 2.7 | `work_mem`: 1MB to 3000kB<br>`checkpoint_completion_target`: 0.5 to 0.63 | `work_mem`: 1MB to 3000kB<br>`random_page_cost`: 4 to 2.7<br>`effective_io_concurrency`: 1 to 33<br>`bgwriter_lru_maxpages`: 50 to 83 | `work_mem`: 1MB to 2000kB<br>`wal_buffers`: 3MB to 6MB | `work_mem`: 1MB to 3000kB<br>`random_page_cost`: 4 to 2.7<br>`effective_io_concurrency`: 1 to 33<br>`wal_buffers`: 3MB to 6MB<br>`max_wal_size`: 512MB to 849MB<br>`checkpoint_completion_target`: 0.5 to 0.63<br>`autovacuum_vacuum_scale_factor`: 0.2 to 0.167<br>`bgwriter_lru_maxpages`: 50 to 83 |
| 2 (2 cores, 1 GB) | Baseline | `work_mem`: 4MB to 6700kB<br>`random_page_cost`: 2 to 1.7 | `work_mem`: 4MB to 6700kB<br>`checkpoint_completion_target`: 0.7 to 0.76 | `work_mem`: 4MB to 6700kB<br>`random_page_cost`: 2 to 1.7<br>`effective_io_concurrency`: 50 to 83<br>`bgwriter_lru_maxpages`: 100 to 166 | `work_mem`: 4MB to 5400kB<br>`wal_buffers`: 8MB to 13MB | `work_mem`: 4MB to 6700kB<br>`random_page_cost`: 2 to 1.7<br>`effective_io_concurrency`: 50 to 83<br>`wal_buffers`: 8MB to 13MB<br>`max_wal_size`: 1GB to 1699MB<br>`checkpoint_timeout`: 5min to 498s<br>`checkpoint_completion_target`: 0.7 to 0.76<br>`autovacuum_vacuum_scale_factor`: 0.15 to 0.117<br>`bgwriter_lru_maxpages`: 100 to 166 |
| 3 (3 cores, 3 GB) | Baseline | `work_mem`: 8MB to 13500kB<br>`random_page_cost`: 1.5 to 1.25 | `work_mem`: 8MB to 13500kB<br>`checkpoint_completion_target`: 0.8 to 0.86 | `work_mem`: 8MB to 13500kB<br>`random_page_cost`: 1.5 to 1.25<br>`effective_io_concurrency`: 100 to 166<br>`bgwriter_lru_maxpages`: 200 to 332 | `work_mem`: 8MB to 10800kB<br>`wal_buffers`: 16MB to 47MB | `work_mem`: 8MB to 13500kB<br>`random_page_cost`: 1.5 to 1.25<br>`effective_io_concurrency`: 100 to 166<br>`wal_buffers`: 16MB to 47MB<br>`max_wal_size`: 2GB to 3399MB<br>`checkpoint_timeout`: 10min to 798s<br>`checkpoint_completion_target`: 0.8 to 0.86<br>`autovacuum_vacuum_scale_factor`: 0.1 to 0.067<br>`bgwriter_lru_maxpages`: 200 to 332 |
| 4 (4 cores, 8 GB) | Baseline | `work_mem`: 16MB to 21700kB<br>`random_page_cost`: 1.1 to 0.85 | `work_mem`: 16MB to 21700kB<br>`checkpoint_completion_target`: 0.9 to 0.96 | `work_mem`: 16MB to 21700kB<br>`random_page_cost`: 1.1 to 0.85<br>`effective_io_concurrency`: 200 to 266<br>`bgwriter_lru_maxpages`: 400 to 532 | `work_mem`: 16MB to 19000kB<br>`wal_buffers`: 64MB to 95MB | `work_mem`: 16MB to 21700kB<br>`random_page_cost`: 1.1 to 0.85<br>`effective_io_concurrency`: 200 to 266<br>`wal_buffers`: 64MB to 95MB<br>`max_wal_size`: 4GB to 5447MB<br>`checkpoint_timeout`: 15min to 1098s<br>`checkpoint_completion_target`: 0.9 to 0.96<br>`autovacuum_vacuum_scale_factor`: 0.05 to 0.017<br>`bgwriter_lru_maxpages`: 400 to 532 |

Results for each run are in `results/tiers/tierN-<attempt>/`, and the analysis is in [the report](../report/report.md).
