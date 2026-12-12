# tier2-01-working_mem-random_page_cost

- Started: 2026-12-11T00:01:06+00:00  commit `170ee07` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 2 (limits in tiers/tier2.json), attempt attempts/tier2/01-working_mem-random_page_cost.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.0-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.75 [0.75-0.75] | 3.51 [3.50-3.55] | 47.11 [46.53-49.72] | 47.09 [46.51-49.70] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.70 [0.70-0.70] | 0.88 [0.88-0.89] | 1.02 [1.02-1.07] | 0.99 [0.99-1.04] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.70 [0.69-0.70] | 0.87 [0.86-0.87] | 1.02 [1.02-1.05] | 0.99 [0.99-1.02] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.95 [2.94-2.96] | 4.22 [4.18-4.23] | 10.34 [9.03-10.79] | 10.32 [9.02-10.77] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.31 [1.31-1.32] | 1.92 [1.83-1.95] | 7.84 [7.48-8.19] | 7.83 [7.46-8.16] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 46.28 [45.79-49.11] | 53.28 [51.02-58.53] | 63.78 [56.78-71.70] | 63.76 [56.74-71.68] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.48 [2.45-2.50] | 4.04 [3.91-4.45] | 9.18 [8.07-11.37] | 9.16 [8.03-11.35] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 75.70 [73.08-79.60] | 88.15 [85.03-95.57] | 106.92 [98.16-109.17] | 106.91 [98.14-109.14] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 1163.73 [1141.79-1164.19] | 1211.58 [1209.92-1312.11] | 1228.72 [1217.75-1321.43] | 1228.70 [1217.73-1321.41] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 1% across trials (max-min as % of median). Stable enough to tune against.
