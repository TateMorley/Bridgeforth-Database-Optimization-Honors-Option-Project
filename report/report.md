# Database Optimization Honors Option

Tate Morley · CS 374 · December 2026

## What It Is

This project is a PostgreSQL database for the food and drink concessions at JMU's Bridgeforth Stadium, paired with a testing framework that simulates a football game day against it and measures how the database performs. It was completed as an honors option for CS 374 and extends the course material from designing and querying a database to operating and tuning one.

The project has three parts. The first is the database itself: twelve tables covering games, concession stands, menus, inventory, customers and orders, loaded with six seasons of synthetic history (about 2 million orders, 5 million order lines and 8 million status changes, or 1.3 GB). The second is a load generator, a program that acts as thousands of fans and stadium staff by sending the database a realistic stream of requests at the rate expected during halftime. The third is a benchmark harness, which configures the server, restores the data to an identical starting state, runs the simulation and records how long every request took.

![Entity relationship diagram of the concessions database](figures/00-schema.svg)

*Figure 1. The database schema.*

The testing is organized around the question of how much does tuning PostgreSQL's configuration change its performance, and how does the size of the machine it runs on affect it? To answer it, I defined four machine sizes organized into tiers, ran six different configurations on each, and repeated every configuration three times, for 72 measured trials in total. The schema, the data, the queries and the request rate were held constant. Server settings and machine size were the variables.

Performance is reported as latency, the time between when a request should have been sent and when its answer arrived. Three percentiles are used throughout:

* **p50** is the median. Half of all requests finished faster than this.
* **p95** is the time within which 95% of requests finished. It describes a bad but ordinary experience.
* **p99** is the time within which 99% of requests finished. It describes the worst case tail.

Percentiles are used in place of averages because a database can serve most requests in a millisecond while a small number take several seconds. An average blends those two groups into a number that describes neither so it was not used during the experiment process.

## What It Does

The database models concessions at Bridgeforth Stadium as they operate over the course of JMU football seasons. Each part of the schema corresponds to something that exists or happens on a game day.

### The stadium and its stands

Bridgeforth seats roughly 25,000 people and is modeled with about ten concession stands, six on the lower level and four on the upper. Each stand has a type (snack, beer, food or mixed) and sells only the items that fit that type, so a beer stand's sales look different from a food stand's. Stands near gates and the middle of the concourse are busier than others, and a few items such as water, hot dogs and soft drinks account for a large share of orders. Both patterns are built into the data and the live simulation using a Zipfian distribution, in which a small number of choices receive most of the traffic. This matters for a database because it means many users compete for the same rows at the same time and maintains the simulations level of realism.

### The seasons

Games are stored individually with a date, opponent and attendance. The history covers six seasons of seven home games each, for 42 games. Every order belongs to a game, which supports two different kinds of questions: what is happening right now during this game, and what has happened across every season on record. Within each game, orders follow the shape of a real football crowd, with about 60% arriving in the 30 minutes around halftime.

### Inventory

Inventory is tracked per stand at two levels. Raw inventory holds ingredients, and finished inventory holds items that are prepared and ready to hand to a customer. A recipe table connects the two by recording how much of each ingredient goes into each menu item. When a fan orders, finished inventory is decremented, and the order fails cleanly if the item is sold out. When a stand restocks, raw ingredients are converted into finished items. Constraints in the database prevent either quantity from going negative.

### Orders

An order is either a walk-up order, which is anonymous, or a mobile order, which must belong to a customer account. Each order has one or more line items and moves through a fixed lifecycle: placed, preparing, ready and picked up, with cancellation allowed before the order is ready. The database enforces this lifecycle with a trigger, so an order cannot jump from placed to picked up, and every status change is written to a history table automatically.

### A game day, as requests

The load generator reduces all of this to eight kinds of requests, each tied to something a person at the stadium would do.

| Request | Who is doing it | What the database does | Share |
| :- | :- | :- | -: |
| `browse_menu` | Fan opening the app | Reads a stand's menu with current availability | 40.7% |
| `check_order_status` | Fan waiting on food | Looks up one order and its items | 30.5% |
| `place_order` | Fan buying something | Creates the order and lines and decrements inventory in one transaction | 15.3% |
| `advance_order_status` | Stand worker | Moves an order to its next lifecycle stage | 10.2% |
| `stand_queue` | Kitchen screen | Finds a stand's open orders, oldest first | 1.5% |
| `restock` | Stand worker | Converts raw ingredients into finished items | 1.5% |
| `sales_report` | Manager | Totals units and revenue by item for one game | 0.25% |
| `season_report` | Administrator | Ranks mobile customers by total spending across all six seasons | 0.1% |

![Share of requests by transaction type](figures/01-workload-mix.svg)

*Figure 2. The workload is dominated by small, fast requests. The expensive reports are rare, as they would be in practice throughout the seasons/years.*

The overall rate is set so that orders arrive at about 8.3 per second (15,000 orders in a 30 minute halftime window), which works out to roughly 55 requests per second of all types. The load generator is open loop, meaning it sends requests on schedule whether or not earlier requests have finished. This mirrors real life, where fans do not stop opening the app because the server is slow, and it ensures that time spent waiting in a queue is counted in the measured latency.

## What I Did

### Building the system

I first wrote the schema and its constraints and triggers, then a data generator that produces the six seasons of history from a fixed random seed so that the same data can be recreated exactly. I wrote the load generator in Python using asyncio and asyncpg, and a harness that automates each experiment from end to end. For every configuration, the harness writes the settings into PostgreSQL, applies the CPU and memory limits, clears the file cache, restarts the server and verifies that the live values are correct. For every trial, it restores the same data snapshot, warms up for two minutes, measures for five minutes and saves the latency of each request along with query statistics and query plans.

The baseline schema intentionally has indexes only on primary keys and unique constraints. This leaves the database with real work to do and keeps the starting point the same for every configuration.

### Defining the tiers

All tests ran on one desktop (AMD Ryzen 7 9850X3D, 32 GB of RAM) with PostgreSQL 16 running in WSL2. To compare machines of different sizes, I defined four tiers and enforced each one with hard CPU and memory caps. They are intended to span a range from a very small cloud instance to a modest dedicated server.

| | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
| :- | -: | -: | -: | -: |
| CPU cores | 0.5 | 2 | 3 | 4 |
| Memory cap | 384 MB | 1 GB | 3 GB | 8 GB |
| `shared_buffers` | 96 MB | 256 MB | 768 MB | 2 GB |
| `effective_cache_size` | 256 MB | 700 MB | 2 GB | 6 GB |
| `maintenance_work_mem` | 32 MB | 64 MB | 256 MB | 512 MB |
| `max_parallel_workers` | 1 | 2 | 3 | 4 |

The significance of these sizes comes from their relationship to the 1.3 GB dataset. Tier 1 can hold only a small fraction of the data in memory and must read from disk constantly. Tier 2 is closer but still cannot hold all of it. Tiers 3 and 4 can serve nearly everything from memory: in the baseline query plans, the heavy queries found 98% and 99.9% of their data already cached, compared with 69% on Tier 2 and 44% on Tier 1.

Each tier also received its own starting values for the ten knobs under study, scaled to what would be reasonable for a machine of that size.

| Knob | What it controls | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
| :- | :- | -: | -: | -: | -: |
| `work_mem` | Memory for each sort or hash before spilling to disk | 1 MB | 4 MB | 8 MB | 16 MB |
| `random_page_cost` | How expensive the planner assumes a random read is, which affects index use | 4 | 2 | 1.5 | 1.1 |
| `effective_io_concurrency` | How many disk reads can be requested at once | 1 | 50 | 100 | 200 |
| `max_parallel_workers_per_gather` | Helper processes a single query may use | 0 | 1 | 2 | 2 |
| `wal_buffers` | Memory for write-ahead log data not yet on disk | 3 MB | 8 MB | 16 MB | 64 MB |
| `max_wal_size` | How much log can accumulate before a checkpoint is forced | 512 MB | 1 GB | 2 GB | 4 GB |
| `checkpoint_timeout` | Time between scheduled checkpoints | 5 min | 5 min | 10 min | 15 min |
| `checkpoint_completion_target` | How much of the interval a checkpoint's writes are spread over | 0.5 | 0.7 | 0.8 | 0.9 |
| `autovacuum_vacuum_scale_factor` | Share of a table that must change before cleanup runs | 0.2 | 0.15 | 0.1 | 0.05 |
| `bgwriter_lru_maxpages` | Pages the background writer may flush per round | 50 | 100 | 200 | 400 |

To ensure the performance identity of each tier was never lost, a knob could move at most 66% of the way from its own starting value to the next tier's starting value. Without this limit, a fully tuned Tier 2 could simply become Tier 3's configuration and the tiers would stop representing different machines. Tier 4 has no tier above it, so its limit reuses the step from Tier 3 to Tier 4. Additionally, I limited the number of values to be adjusted per run to two and any changes to any knobs' values had to start from a previous run (excluding attempt 05). This was intended to isolate the affects of each value as much as possible. `max_parallel_workers_per_gather` had no usable room under this rule and was never changed.

### Establishing that Tier 1 could run at all

Before the real experiments, I ran short tests of each tier at the full halftime rate. Tiers 2, 3 and 4 handled it without errors. Tier 1 did not: requests piled up past 3,500 in under two minutes and the Linux out-of-memory killer terminated PostgreSQL. It failed again at 75% load and held steady at 50%.

Three report queries were responsible for most of the work, so I halved their share of the workload and kept everything else, including the order rate, unchanged. All four tiers then ran the same mix at the same rate for every experiment in this report. This left Tier 1 operating very close to its limit, which proved to be informative.

### The runs

Each tier ran six configurations, numbered 00 through 05. Before running each one, I wrote down a prediction of what would happen and why. The sequence was designed so that each run either tested a new knob or checked an explanation for something seen in an earlier run.

#### Attempt 00: Baseline

Nothing was changed. Each tier ran with its starting values. This is the control that every later attempt on that tier is compared against.

#### Attempt 01: `work_mem` and `random_page_cost`

**Starting from:** the baseline.

| Knob | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
| :- | -: | -: | -: | -: |
| `work_mem` | 1 MB → 3000 kB | 4 MB → 6700 kB | 8 MB → 13500 kB | 16 MB → 21700 kB |
| `random_page_cost` | 4 → 2.7 | 2 → 1.7 | 1.5 → 1.25 | 1.1 → 0.85 |

**Purpose:** `work_mem` was the main variable of interest, so it was raised to its limit first. `random_page_cost` was lowered alongside it, which makes the planner more willing to use indexes.

**Prediction:** Little change on Tier 1, since 3 MB is still far too small for its largest sort. A modest gain of about 5% on Tier 2, no change on Tier 3, and a small gain of 3% to 6% on Tier 4, where the new value might be large enough for the sort to fit in memory. I did not expect `random_page_cost` to do anything on any tier.

#### Attempt 02: `work_mem` and `checkpoint_completion_target`

**Starting from:** the baseline. `random_page_cost` returned to its original value.

| Knob | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
| :- | -: | -: | -: | -: |
| `work_mem` | 1 MB → 3000 kB | 4 MB → 6700 kB | 8 MB → 13500 kB | 16 MB → 21700 kB |
| `checkpoint_completion_target` | 0.5 → 0.63 | 0.7 → 0.76 | 0.8 → 0.86 | 0.9 → 0.96 |

**Purpose:** Attempt 01 produced two surprises: the season report became much slower on Tier 4, and the sales report became much faster on Tier 2. Because attempt 01 changed two knobs, either could have been responsible. Attempt 02 kept the `work_mem` change and dropped the `random_page_cost` change, which separates the two. It also introduced a checkpoint setting to see whether spreading out disk writes would help.

**Prediction:** Tier 4's season report would be slow again (implicating `work_mem`), Tier 2's sales report would go back to being slow (implicating `random_page_cost`), and the checkpoint setting would have no visible effect.

#### Attempt 03: `bgwriter_lru_maxpages` and `effective_io_concurrency`

**Starting from:** attempt 01, the better of the first two. It kept 01's `work_mem` and `random_page_cost`.

| Knob | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
| :- | -: | -: | -: | -: |
| `bgwriter_lru_maxpages` | 50 → 83 | 100 → 166 | 200 → 332 | 400 → 532 |
| `effective_io_concurrency` | 1 → 33 | 50 → 83 | 100 → 166 | 200 → 266 |

**Purpose:** To test whether the two main I/O settings could add anything on top of the best configuration found so far.

**Prediction:** No meaningful change from attempt 01. The background writer had very little modified data to flush, and the prefetching controlled by `effective_io_concurrency` applies to a type of scan these queries rarely or never use.

#### Attempt 04: a smaller `work_mem` increase, and `wal_buffers`

**Starting from:** the baseline.

| Knob | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
| :- | -: | -: | -: | -: |
| `work_mem` | 1 MB → 2000 kB | 4 MB → 5400 kB | 8 MB → 10800 kB | 16 MB → 19000 kB |
| `wal_buffers` | 3 MB → 6 MB | 8 MB → 13 MB | 16 MB → 47 MB | 64 MB → 95 MB |

**Purpose:** By this point the query plans suggested a specific explanation for the Tier 4 slowdown: at 21700 kB, the planner believed a hash table would fit in memory and switched from a parallel plan to a serial one. That explanation makes a testable prediction. An increase that stops short of the threshold should not cause the slowdown. Attempt 04 raised `work_mem` only about halfway, which also provides a middle point for measuring how the benefit scales on the smaller tiers.

**Prediction:** Tier 4's season report would stay fast. Tiers 1 and 2 would see part of attempt 01's improvement, Tier 3 would not move, and `wal_buffers` would do nothing because the workload writes very little. If Tier 4 was still slow, my explanation was wrong.

#### Attempt 05: everything at its limit

**Starting from:** the baseline. Every knob with room to move was set to its limit at once.

| Knob | Tier 1 | Tier 2 | Tier 3 | Tier 4 |
| :- | -: | -: | -: | -: |
| `work_mem` | 3000 kB | 6700 kB | 13500 kB | 21700 kB |
| `random_page_cost` | 2.7 | 1.7 | 1.25 | 0.85 |
| `effective_io_concurrency` | 33 | 83 | 166 | 266 |
| `wal_buffers` | 6 MB | 13 MB | 47 MB | 95 MB |
| `max_wal_size` | 849 MB | 1699 MB | 3399 MB | 5447 MB |
| `checkpoint_timeout` | 5 min (no room) | 498 s | 798 s | 1098 s |
| `checkpoint_completion_target` | 0.63 | 0.76 | 0.86 | 0.96 |
| `autovacuum_vacuum_scale_factor` | 0.167 | 0.117 | 0.067 | 0.017 |
| `bgwriter_lru_maxpages` | 83 | 166 | 332 | 532 |

**Purpose:** To test the naive strategy of turning every available knob up together, and to see whether the settings that had done nothing individually would do something in combination.

**Prediction:** Roughly the same results as attempt 01, since `work_mem` and `random_page_cost` were the only knobs that had clearly moved anything. That includes the slow season report on Tier 4.

## What I Learned

### The starting point

The baselines alone show how differently the same workload behaves across the four tiers.

![Baseline p95 latency for each transaction type on each tier](figures/02-baseline-by-transaction.svg)

*Figure 3. Baseline p95 latency by request type. Note that the horizontal axis is logarithmic, so each gridline is ten times the previous one.*

On Tiers 2, 3 and 4, the common requests are nearly indistinguishable: a menu loads in about a millisecond and an order is placed in under five. Tier 1 is slower by one to two orders of magnitude on every request type, including ones that are trivial by themselves, because small requests get stuck behind large ones on half a core.

The gap between tiers is widest on the reports. A season report has a baseline p95 of about 0.6 seconds on Tiers 3 and 4, 1.6 seconds on Tier 2 and 23 seconds on Tier 1. This determined where tuning could make a difference. A request that already finishes in one millisecond from memory has almost nothing to gain from a configuration change.

### How each knob played a part

#### `work_mem` (changed in attempts 01, 02, 04 and 05)

`work_mem` was the most consequential knob in the study, and its effect ran in opposite directions depending on the tier.

![Season report p95 latency for each attempt on each tier](figures/03-season-report-p95.svg)

*Figure 4. Season report p95 latency. The season report sorts and groups millions of rows, so it is the request most sensitive to `work_mem`.*

On **Tier 1**, every configuration that raised `work_mem` improved the season report. The query plans show why: in attempt 01 the report's hash join went from being split into 32 batches on disk to 8. The size of the improvement needs care, however. The median p95 fell from 23.4 to 6.4 seconds (73%), but because one baseline trial collapsed, that baseline median is the slower of its two healthy trials. Comparing each trial with its own counterpart, the improvement was 73% in trial 1 and 28% in trial 3. The direction is reliable and the exact size is not.

On **Tier 2**, the hash join dropped from 8 batches to 4. Median season report latency improved modestly, from 1.25 seconds to between 1.16 and 1.21 seconds. The p95 values jump around more (including an increase in attempt 02) because a trial contains only 13 to 29 season reports, so one slow request can set the p95.

On **Tier 3**, nothing happened. The sort needs about 19 MB per process and the highest value allowed was 13.5 MB. A sort that does not fit in memory spills to disk whether it misses by a little or by a lot, so the query plans were identical to the baseline.

On **Tier 4**, more memory made the report about 66% *slower*. This is discussed in detail below.

The temporary file measurements support this reading directly.

![Gigabytes spilled to temporary files per trial for each attempt and tier](figures/06-temp-spill.svg)

*Figure 5. Data written to temporary files per trial. Spilling fell substantially on Tier 1, fell somewhat on Tier 2 and did not change at all on Tiers 3 and 4.*

Because attempts 00, 04 and 02 ran `work_mem` at three different levels, they can also be read as a dose response.

![Season report median latency at three work_mem levels per tier](figures/05-work-mem-dose.svg)

*Figure 6. Season report median latency at the baseline, halfway and maximum `work_mem` values. Attempts 04 and 02 each changed one other knob as well, neither of which showed a measurable effect of its own.*

The four panels show four different relationships: diminishing returns on Tier 1 (most of the benefit arrived by the halfway point), a small gain on Tier 2, a flat line on Tier 3 and a sharp threshold on Tier 4. According to these results, there appears no universal correct direction to turn this knob for all tiers.

#### `random_page_cost` (changed in attempts 01, 03 and 05)

This was one of the knobs I expected to do nothing and the one that produced the cleanest result in the study.

![Sales report p95 latency for each attempt on each tier](figures/04-sales-report-p95.svg)

*Figure 7. Sales report p95 latency. On Tier 2, the report is fast in exactly the three attempts that lowered `random_page_cost` (01, 03 and 05) and slow in the three that did not (00, 02 and 04).*

On Tier 2, lowering the value from 2 to 1.7 caused the planner to stop scanning the entire `order_items` table for the sales report and to look up the needed rows through an existing index. The p95 fell from 201 ms to between 84 and 93 ms in all three attempts that included the change. In the two tuned attempts that raised `work_mem` without it, the p95 stayed between 207 and 218 ms. This on-off pattern across six independent configurations is strong evidence that `random_page_cost`, and not `work_mem`, was responsible.

On Tiers 3 and 4, the same kind of change did nothing, since the data was already in memory and the existing plans were already good. On Tier 1, the sales report improved in every tuned attempt, including those that did not touch this knob, so its gains there are better attributed to `work_mem`.

#### `checkpoint_completion_target` (changed in attempts 02 and 05)

No measurable effect. A checkpoint is the point at which PostgreSQL flushes accumulated changes to disk, and this setting controls how gradually it does so. The workload writes relatively little, and on Tiers 3 and 4 the checkpoint interval (10 and 15 minutes) is longer than an entire trial, so in many trials there was likely no scheduled checkpoint for the setting to act on. This result shows that the knob did not matter for this test. However, it does not show that the knob does not matter.

#### `bgwriter_lru_maxpages` and `effective_io_concurrency` (changed in attempts 03 and 05)

No measurable effect. Attempt 03 is attempt 01 with these two knobs added, which makes the comparison direct. Temporary file usage was identical between the two on every tier, the Tier 2 sales report was 88 ms and 84 ms, and the Tier 4 season report was 976 ms and 981 ms. Every difference between 01 and 03 is within normal variation between runs. This matched the prediction.

#### `wal_buffers` (changed in attempts 04 and 05)

No measurable effect. This setting sizes a buffer for data about to be written to the write-ahead log. With roughly three quarters of requests being pure reads, the existing buffers were never a constraint.

#### `max_wal_size`, `checkpoint_timeout` and `autovacuum_vacuum_scale_factor` (changed in attempt 05 only)

No effect could be identified. These moved only in attempt 05, together with everything else (as they were predicted to have the least effect), and attempt 05 behaved similarly to attempt 01. All three govern behavior that builds up over long periods or heavy writing, and a seven minute trial with a light write load is poorly suited to testing them.

### Important changes between runs

**From 00 to 01: the two surprises.** Attempt 01 produced the largest improvements in the study on Tiers 1 and 2, and also an unexpected 66% regression in Tier 4's season report (587 ms to 976 ms). It raised the two questions that shaped the rest of the experiments: why more memory would make a query slower, and which of the two knobs sped up Tier 2's sales report.

**From 01 to 02: separating the two knobs.** Removing the `random_page_cost` change answered both questions at once. Tier 4's season report stayed slow (1,002 ms), which implicates `work_mem` in the regression. Tier 2's sales report returned to its slow baseline (218 ms), which credits `random_page_cost` with that improvement. This was the most informative single step in the project.

**From 01 to 03: a null result.** Adding two I/O knobs to the best configuration changed nothing. This narrowed the field to `work_mem` and `random_page_cost` as the settings that mattered for this workload.

**From 02 to 04: testing the explanation.** The captured query plans for Tier 4 suggested the following mechanism. The season report's join builds a hash table of about 40 MB. PostgreSQL lets a hash use twice `work_mem`, so at 16 MB the limit is 32 MB and a serial plan would have to split the join up, which makes a parallel plan look better. At 21.7 MB the limit is 43 MB, the hash table fits, and the planner chooses the serial plan. That plan joins in one pass but then sorts everything in a single process:

| | `work_mem` = 16 MB | `work_mem` = 21.7 MB |
| :- | :- | :- |
| Join | Parallel hash join | Serial hash join |
| Sort | Three processes, about 19 MB each | One process, 57 MB |
| Time in captured plan | 710 ms | 1,282 ms |

If this was right, then 19 MB (a 38 MB limit, just under the 40 MB table) should leave the query fast. Attempt 04 ran at 19 MB and the season report came in at 589 ms, within 3 ms of the baseline. The prediction held.

**From 04 to 05: confirming it from the other side.** Attempt 05 put `work_mem` back at 21.7 MB, and the Tier 4 slowdown returned (1,027 ms). Across all six attempts, the report was fast in both configurations below the threshold and slow in all four above it.

### Where the predictions were wrong

Writing predictions in advance made it possible to tell the difference between understanding a result and rationalizing it afterward. The most useful ones were the ones that failed.

* **Tier 1, attempt 01.** I predicted a negligible change because 3 MB was still far below what the largest sort needed. I was reasoning only about the sort. The hash join benefited from every increment, with its batches falling from 32 to 8, and on a machine where temporary file I/O was 57% of the query's time, that mattered a great deal.
* **Tier 4, attempt 01.** I predicted a small improvement and got a 66% regression. I had assumed more memory could only help or do nothing. In fact, `work_mem` is also an input to the query planner, and changing it can change which plan is chosen, including to a worse one.
* **Tier 2, attempt 01.** I predicted that `random_page_cost` would have no effect because I did not see an index the planner could switch to. There was one, and the change cut the sales report's p95 by more than half.

### Stability on Tier 1

One result is not captured by any single latency number. At baseline, Tier 1 was unstable: two trials completed normally and the third collapsed, with 3,214 requests timing out, 3,341 dropped and 45 errors.

![Overall p95 latency for every individual Tier 1 trial](figures/08-tier1-trials.svg)

*Figure 8. Every Tier 1 trial. The vertical axis is logarithmic. Trial 2 uses the heaviest of the three request schedules and is the slowest trial in every configuration.*

None of the 15 tuned trials on Tier 1 collapsed. There were no timeouts or dropped requests in any of them and a single error in total. Reducing the time the heavy queries spend on disk appears to have given the machine enough headroom to recover from bursts that would otherwise snowball. With one baseline failure to compare against, this is suggestive and not conclusive, but for a system operating near its limit it may be the most practically important effect of tuning.

### Comprehensive report

Figure 9 brings the full study together. Each cell is the change in p95 latency for one type of request under one attempt, relative to that tier's own baseline.

![Heatmaps of percent change in p95 latency by tier, attempt and request type](figures/07-change-from-baseline.svg)

*Figure 9. Change in p95 latency from each tier's baseline, using the median of three trials. Blue is faster and red is slower. Tier 1 percentages are measured against a baseline median that includes a collapsed trial and likely overstate the improvement.*

The complete results for the headline measures are below.

| Tier | Measure | 00 | 01 | 02 | 03 | 04 | 05 |
| :- | :- | -: | -: | -: | -: | -: | -: |
| 1 | All requests p95 (ms) | 73.7 | 33.6 | 50.8 | 37.8 | 43.8 | 41.4 |
| 1 | All requests p99 (ms) | 638 | 231 | 321 | 229 | 271 | 275 |
| 1 | Sales report p95 (ms) | 11,910 | 2,307 | 4,265 | 2,388 | 3,427 | 3,210 |
| 1 | Season report p95 (ms) | 23,366 | 6,405 | 10,694 | 6,906 | 11,056 | 9,580 |
| 2 | All requests p95 (ms) | 3.7 | 3.5 | 3.5 | 3.6 | 3.7 | 3.7 |
| 2 | All requests p99 (ms) | 46.6 | 47.1 | 48.2 | 47.1 | 46.0 | 48.6 |
| 2 | Sales report p95 (ms) | 201 | 88 | 218 | 84 | 207 | 93 |
| 2 | Season report p95 (ms) | 1,603 | 1,212 | 1,979 | 1,270 | 1,280 | 1,399 |
| 3 | All requests p95 (ms) | 3.6 | 3.4 | 3.4 | 3.4 | 3.6 | 3.6 |
| 3 | All requests p99 (ms) | 36.6 | 35.4 | 35.7 | 35.9 | 35.3 | 36.0 |
| 3 | Sales report p95 (ms) | 79 | 74 | 74 | 73 | 75 | 78 |
| 3 | Season report p95 (ms) | 628 | 589 | 608 | 627 | 598 | 622 |
| 4 | All requests p95 (ms) | 3.6 | 3.5 | 3.6 | 3.5 | 3.5 | 3.6 |
| 4 | All requests p99 (ms) | 36.4 | 35.3 | 35.9 | 34.9 | 35.7 | 36.3 |
| 4 | Sales report p95 (ms) | 60 | 60 | 57 | 57 | 61 | 61 |
| 4 | Season report p95 (ms) | 587 | 976 | 1,002 | 981 | 589 | 1,027 |

Taken as a whole, the study supports six conclusions.

1. **The value of tuning depended on how constrained the machine was.** Tier 1, which was short on both CPU and memory, improved across nearly every measure. Tier 2 improved on specific reports. Tier 3 did not meaningfully change. Tier 4 either did not change or got worse.
2. **Two knobs out of the ten accounted for every effect I could identify.** `work_mem` and `random_page_cost` moved results. The background writer, I/O concurrency, checkpoint target and WAL buffer settings showed nothing measurable, and the remaining settings were either not tested in isolation or not changed at all.
3. **Both knobs that mattered worked at least partly by changing decisions or thresholds inside the database.** `random_page_cost` flipped a full table scan into an index lookup, and `work_mem` flipped a parallel plan into a serial one. This is why their effects appeared suddenly at certain values and not gradually, and why query plans were necessary to explain them.
4. **More resources for a query is not automatically better.** The clearest controlled result in the project is that raising `work_mem` from 19 MB to 21.7 MB on Tier 4 made a report substantially slower.
5. **Turning everything up was no better than turning the right things up.** Attempt 05 changed eight or nine knobs and did not beat attempt 01, which changed two. On Tier 4 it was worse than leaving the defaults alone.
6. **Overall latency can hide everything interesting.** On Tiers 2 through 4, overall p95 stayed between 3.4 and 3.7 ms in all 18 configurations, while season and and sales report times on those same tiers improved by more than half or slowed down by two thirds. A tuning effort judged only by the headline number would have concluded that nothing happened.

For an actual deployment of this system, these results would suggest the following configurations from among those tested: attempt 01 on Tiers 1 and 2, the defaults or any attempt on Tier 3, and the defaults or attempt 04 on Tier 4.

## What I'd Do Differently

### Limitations

The results should be read with several constraints in mind.

* **Time.** This was completed within a single semester alongside other coursework, and the bulk of the measured experiments were run in about a week. That limited the study to six configurations per tier, three trials per configuration and five measured minutes per trial. Some effects, particularly those involving checkpoints and vacuuming, take longer than that to appear.
* **Experience.** I came into this project with an amateur level of knowledge of database tuning. Much of what would inform good experimental choices, such as which settings are likely to matter for a given workload and how the query planner uses them, I learned by running the experiments. Several decisions that look questionable in hindsight were made before I had that understanding.
* **Sample size.** Three trials is a small number, and the season report ran only 13 to 29 times per trial. Its p95 values in particular can be moved by a single request. Runs from different sessions also drifted by roughly 12% on requests that no knob should have affected, so small differences cannot be distinguished from noise.
* **Simulated environment.** The tiers are resource caps on one desktop using WSL2, and they do not reproduce the storage or networking of real servers of those sizes. The data is synthetic, and the workload proportions are reasoned estimates that have not been checked against actual Bridgeforth sales.

### A larger and better chosen pool of knobs

The main thing I would change is which knobs I tested. Despite my best efforts, I did not do a great job of selecting them. A large share of my ten were settings related to writes, checkpoints and cleanup, and I then tested them against a workload that is mostly reads in trials lasting seven minutes. In hindsight, it is not surprising that they did nothing. Meanwhile, settings with a more direct path to affecting this workload were either held fixed as part of the tier definition or never considered.

A second version of the study would start by profiling the workload to find where the time actually goes, and then build a larger pool of candidate knobs around that. Strong candidates would include:

* `shared_buffers` and `effective_cache_size`, which directly affect caching and the planner's assumptions about it, and which I fixed per tier
* `hash_mem_multiplier`, which sits directly inside the Tier 4 threshold behavior
* `max_parallel_workers_per_gather`, which my 66% rule prevented me from changing at all despite parallelism turning out to be central to the Tier 4 result
* planner cost settings such as `cpu_tuple_cost`, `parallel_setup_cost` and `parallel_tuple_cost`, which influence the same kinds of plan choices that produced my largest effects


### One knob at a time, then combinations

The second major change would be the method. Most of my attempts changed two knobs at once and the last changed nearly all of them. I was able to untangle the important results using query plans and follow-up runs, but that was partly luck in how the attempts happened to line up. A more extensive methodology would proceed in stages:

1. **Establish the noise floor.** Run the baseline many times before changing anything, so that there is a measured threshold for what counts as a real effect.
2. **Screen each knob individually.** Change one knob from the baseline at a time, at several values (for example low, medium and high), with everything else held fixed. This identifies which knobs matter and whether their effect is gradual or has a threshold.
3. **Map the thresholds.** For any knob that causes a jump, run additional values around the jump to locate it, as attempt 04 did somewhat by accident for `work_mem` on Tier 4.
4. **Test pairs of the knobs that survived.** Run the important knobs in a factorial design: neither changed, A only, B only and both. This is the only way to detect interactions, where two settings together do something that neither does alone.
5. **Build up and validate.** Combine the winning values into a candidate configuration for each tier, then test it against the baseline in alternating runs in the same session, with more trials and longer durations, so that drift between sessions cannot be mistaken for improvement.

This would take considerably more machine time, but the harness built for this project already automates most of the work. The limiting factor would be designing the experiments well, which is the part I now feel much better equipped to do.

### A larger simulation with more closely spaced tiers

I would also run the study at a much larger scale. The simulation was just big enough to put real pressure on Tiers 1 and 2, but I did not expect Tiers 3 and 4 to outperform them by as much as they did. The 1.3 GB dataset fits almost entirely in memory on the two larger tiers, which served 98% and 99.9% of the data for the heavy queries from cache, and 55 requests per second came nowhere near their limits. As a result, the study says much more about tuning a constrained machine than about tuning a capable one. A knob cannot show much benefit on a server that is not struggling.

A second version would change three things:

* **Increase the size of the database** until it is well beyond what Tier 3 can hold in memory and large enough to pressure Tier 4, so that disk reads, caching and spilling matter on every tier.
* **Increase the number of queries running**, both in overall request rate and in how many heavy queries run concurrently, so that Tiers 3 and 4 have to compete for CPU, memory and I/O the way Tiers 1 and 2 did.
* **Narrow the gaps between the tiers.** Tier 1 and Tier 4 differ by a factor of 8 in CPU and more than 20 in memory. Tiers with smaller steps between them would show how the effect of a knob changes as resources grow, and where it starts or stops mattering, instead of jumping from a machine that is overwhelmed to one that is comfortable.

### Beyond configuration

Finally, this study deliberately left the schema and queries alone, and there is good reason to think that is where the largest gains are. The `stand_queue` request scans the entire orders table to find a handful of open orders because there is no index on stand or status. An index designed for that query would likely outperform any combination of settings tested here. Comparing the best configuration against a few well placed indexes would be a natural next experiment.
