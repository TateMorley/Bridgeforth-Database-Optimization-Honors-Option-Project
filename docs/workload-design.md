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
| `stand_queue(stand)` | 3% | read | a stand's open orders, oldest first; the kitchen screen |
| `restock` | 1.5% | write | raw -> finished conversion (uses recipes) |
| `sales_report(game)` | 0.5% | read (heavy aggregate) | admin/ops; the occasional expensive query that disturbs everything else |

Weights are a starting hypothesis, not data: they are configurable and the report states
this plainly.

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
   trial-to-trial spread of the baseline.
6. Save raw per-request output and `pg_stat_statements` snapshot into `results/<experiment>/`.

## 7. Environment

> Dec 5: the tier study replaces the single native Windows setup described below. See
> `docs/tier-study-plan.md`.

- PostgreSQL 16 installed directly on the benchmark PC (no Docker), so the database gets the
  whole machine and the hardware is simple to report. Config is `postgres/postgresql.conf`,
  applied with `ALTER SYSTEM` by `db/setup.py`; every run saves the live non-default settings.
- Every run records the host's CPU model, logical core count, RAM, OS, and Postgres version in
  `results/<name>/run.json`, so each number can be traced to the machine that produced it.
- Load generator and DB share the machine, which adds noise: nothing else runs during a
  benchmark, and the baseline's trial-to-trial spread is checked before tuning starts.
- The committed memory settings (shared_buffers 512MB, effective_cache_size 1GB) are a
  deliberately modest baseline; raising them to fit the PC is itself a config experiment.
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

An eighth transaction (weight 0.2) totals spending per mobile customer across all history.
It groups and sorts millions of rows so that `work_mem` has a measurable effect.
