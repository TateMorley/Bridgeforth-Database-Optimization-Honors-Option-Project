# Workload design

Decisions made in Phase 0, written down so they can be defended at the check-in and
so the load generator in Phase 1 has a spec to implement.

## 1. What the real system looks like (and why we scale it up)

| Quantity | Value | Basis |
|---|---|---|
| Attendance | ~25,000 | Bridgeforth capacity (see project-idea-notes.md) |
| Stands | 10 (6 on level 1, 4 on level 2) | proposal: "approximately ten" |
| Orders per game | ~25,000 | ~1 order per attendee (a group order counts once) |
| Lines per order | ~2.5 avg | food + drink + snack |
| Rush shape | ~60% of orders in the ~30 min around halftime | typical concessions pattern |

Honest observation: 15,000 orders in 30 minutes is **about 8 orders/second** across the
whole stadium. Postgres does that on a laptop without noticing. So the benchmark is not
"can it handle a game day" (it can); it is a **capacity test**: apply a load multiplier
(1x, 10x, 50x, 100x...) and find where latency and throughput break, and what moves
the break point. That is the story the report tells: "one stadium is easy; here is what
happens when the same schema serves a conference of stadiums, or every seat orders."
Report load as a multiple of real halftime rate.

## 2. Data scale

History is loaded for several seasons so the big tables are in the millions:

| Table | Target rows |
|---|---|
| games | 42 (6 seasons x 7 home games) |
| customers | 200,000 |
| orders | ~1,050,000 |
| order_items | ~2,600,000 |
| order_status_history | ~4,200,000 |
| stand_inventory_*, menu, recipes | tiny (hundreds) |

Scale is a generator parameter (`--scale 0.1` for development). Seeded RNG so every load
is byte-identical and re-loadable.

## 3. Transaction mix

Each simulated client picks the next transaction by these weights.

| Transaction | Weight | Type | Justification |
|---|---|---|---|
| `browse_menu(stand)` | 40% | read | opening a stand's menu with availability joined from finished inventory; every order starts here |
| `check_order_status(order)` | 30% | read | mobile app polls while waiting; in practice polling outnumbers placement |
| `place_order` | 15% | write (multi-table, one txn) | insert order + lines, decrement finished inventory, fail cleanly if out of stock |
| `advance_order_status` | 10% | write (hot rows) | kitchen/runner moves placed -> preparing -> ready -> picked_up |
| `stand_queue(stand)` | 1.5% (3% until Dec 9) | read | a stand's open orders, oldest first; the kitchen screen |
| `restock` | 1.5% | write | raw -> finished conversion (uses recipes) |
| `sales_report(game)` | 0.25% (0.5% until Dec 9) | read (heavy aggregate) | admin/ops; the occasional expensive query that disturbs everything else |

Weights are a starting hypothesis, not data: they are configurable and the report states
this plainly. `season_report` (section at the end) is the eighth transaction. The three report
weights were halved on Dec 9; see "Changed Dec 9" at the end of this file.

## 4. Skew model (Zipfian)

Uniform random keys hide almost every interesting phenomenon, so access is skewed:

| Dimension | Distribution | Default s | Why |
|---|---|---|---|
| Menu item chosen | Zipf over items | 1.1 | hot dogs and drinks dominate; contends on the same inventory rows |
| Stand chosen | Zipf over stands | 0.8 | stands near gates and concourse centers are busier |
| Customer | Zipf over customers | 0.9 | a few very active app users |
| Order checked/advanced | recency-weighted | n/a | status checks hit orders placed in the last minutes, not last season |

`s` is a CLI parameter. The skew sweep (s = 0, 0.6, 1.0, 1.4) is a planned experiment:
show how contention on hot inventory rows changes as the distribution flattens.

## 5. Load generation method

- **Open loop.** Requests are issued on a schedule (Poisson arrivals at the target rate)
  regardless of whether earlier requests have returned.
- **Coordinated omission.** A closed-loop driver (wait for response, then send next)
  hides queueing delay when the database stalls. Latency is measured from the
  *intended send time*, not the actual send time. The README explains this and shows the
  difference between the two measurements on one run.
- **Metrics:** p50 / p95 / p99 latency per transaction type, throughput, error and
  out-of-stock rates. Never averages.

## 6. Benchmark protocol

1. Fresh copy of the snapshot database (bench.py does this per trial), data loaded, `VACUUM ANALYZE`, restart (cold cache) or warm explicitly.
2. Warm-up period (default 60 s), discarded.
3. Steady-state measurement window (default 5 min).
4. Repeat for at least 5 trials; report median and spread (min-max or IQR) of each percentile.
5. A configuration change is accepted as "better" only if the improvement exceeds the
   trial-to-trial spread of the default run.
6. Save raw per-request output and `pg_stat_statements` snapshot into `results/<experiment>/`.

## 7. Environment

The benchmark environment is the four-tier setup in `docs/tier-study-plan.md`: PostgreSQL 16
in Ubuntu with per-tier CPU and memory limits, and the load generator on the host.

- Every run records the host's CPU model, logical core count, RAM, OS and Postgres version, and
  the live non-default settings, in `results/<name>/run.json`.
- Nothing else runs during a benchmark, and trial-to-trial spread is checked before trusting
  a difference.
- Language: Python (asyncio + asyncpg) for the generators and harness.

## 8. Planted pathologies (initial list for the catalog)

Chosen so each is realistic in this domain and has an observable symptom:

1. Unindexed FK: `order_items.order_id` is the PK prefix, but `orders.stand_id` / `customer_id` /
   `status` have no index, so the stand queue and "my orders" scan the table.
2. Type mismatch: a lookup that compares a `bigint` column to a `numeric`/`text` parameter and silently skips the index.
3. Function on an indexed column: `WHERE date(placed_at) = ...` or `lower(email) = ...`.
4. Correlated columns: `stand_id` and `item_id` strongly correlated (a beer stand sells beer), planner underestimates the join.
5. N+1: the app fetches an order, then each line item in a loop.
6. Bloat: `orders.status` updated 3-4 times per row with default autovacuum on a growing table.

## Added Dec 5: season_report

An eighth transaction (weight 0.2 until Dec 9, now 0.1) totals spending per mobile customer across all history.
It groups and sorts millions of rows so that `work_mem` has a measurable effect.

## Changed Dec 9: report weights halved

**What changed.** In `DEFAULT_MIX` (`loadgen/workload.py`): `stand_queue` 3% to 1.5%,
`sales_report` 0.5% to 0.25%, `season_report` 0.2% to 0.1%. The other five weights are
unchanged. The weights now sum to 98.35. Every tier runs this same mix, and each run's
`run.json` records the mix it used.

**Why.** Tier 1 (0.5 CPU, 384 MB) could not survive the old mix at 1x. In the Dec 9 smoke tests:

| Tier 1 load | What happened |
|---|---|
| 1x | requests in flight grew from under 20 to over 3,500 in under two minutes; afterwards the Linux out-of-memory killer ended a Postgres process and the server stopped |
| 0.75x | fine for about 80 s, then the same pile-up and a dropped connection |
| 0.5x | held for the full 7 minutes (120 s warm-up + 300 s measured), 0 errors, in-flight stayed at 1 to 6 |

Tiers 2, 3 and 4 kept up at 1x with 0 errors. At 0.5x on Tier 1, three queries did most of the
work, because the baseline schema has no index for them (section 8, item 1) and 384 MB cannot
cache the tables:

| Query | Data touched per call | Temp spill per call | Tier 1 p50 at 0.5x |
|---|---|---|---|
| `stand_queue` | about 160 MB (scans all of `orders`) | none | 376 ms |
| `sales_report` | about 410 MB | about 100 MB | 1.6 s |
| `season_report` | about 410 MB | about 370 MB | 5.5 s |

Together they spilled 8.9 GB to temp files in 5 minutes. Halving their weights at 1x gives the
same report-query rate as the 0.5x run that survived, while fan traffic stays at the real rate.
The growth of open orders was not the cause: these queries scan the whole table whether 1,500
or 5,000 orders are open.

**What did not change.** The order rate. `engine.total_rate()` sets the total rate from
`place_order`'s share of the mix, so orders still arrive at 15,000 per 30 minutes (8.33 per
second). The 1x target moves from about 55.7 to about 54.6 transactions per second.

**Caveats to state in the report.**
- The weights remain a hypothesis, not measured data, as in section 3. Report queries are rarer,
  so their disturbance of everything else is milder than in the original design.
- `season_report` now sends about 17 requests per 5 minute trial at 1x (about 33 before), so read
  its p95 with care.
- Smoke test results from before this change used the old mix and were replaced by the real runs.
