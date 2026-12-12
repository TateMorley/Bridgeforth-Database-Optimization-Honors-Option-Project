# tier3-01-working_mem-random_page_cost

- Started: 2026-12-10T23:39:50+00:00  commit `170ee07` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 3 (limits in tiers/tier3.json), attempt attempts/tier3/01-working_mem-random_page_cost.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.0-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.75 [0.75-0.75] | 3.38 [3.37-3.42] | 35.44 [35.32-37.77] | 35.42 [35.31-37.75] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.70 [0.70-0.70] | 0.89 [0.89-0.89] | 1.06 [1.04-1.06] | 1.03 [1.01-1.03] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.70 [0.70-0.70] | 0.88 [0.87-0.88] | 1.03 [1.02-1.04] | 1.01 [0.98-1.01] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.90 [2.89-2.93] | 3.94 [3.93-4.03] | 4.79 [4.52-8.52] | 4.78 [4.50-8.50] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.31 [1.31-1.31] | 1.71 [1.66-1.73] | 2.99 [2.69-6.74] | 2.96 [2.67-6.72] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 35.02 [34.95-37.22] | 46.70 [41.76-47.02] | 55.97 [54.73-74.42] | 55.94 [54.69-74.41] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.48 [2.44-2.52] | 3.70 [3.47-4.01] | 4.24 [4.19-7.29] | 4.18 [4.17-7.27] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 53.67 [52.74-55.51] | 73.78 [69.07-76.25] | 78.60 [77.63-93.92] | 78.58 [77.61-93.89] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 535.79 [535.13-538.15] | 589.41 [577.03-767.33] | 615.45 [588.11-801.58] | 615.43 [588.09-801.55] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 2% across trials (max-min as % of median). Stable enough to tune against.
