# tier1-03-bgwriter_lru_maxpages-effective_io_concurrency

- Started: 2026-12-12T22:09:39+00:00  commit `37b16a3` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 1 (limits in tiers/tier1.json), attempt attempts/tier1/03-bgwriter_lru_maxpages-effective_io_concurrency.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.78 [0.78-0.82] | 37.80 [21.24-62.57] | 228.69 [163.43-386.64] | 228.67 [163.41-386.61] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.73 [0.73-0.75] | 9.45 [1.04-40.39] | 54.41 [34.05-73.07] | 54.39 [33.50-73.05] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.73 [0.73-0.75] | 5.22 [1.27-36.23] | 49.27 [35.46-72.36] | 49.25 [35.28-72.34] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.27 [3.27-3.57] | 49.51 [32.69-77.18] | 74.36 [60.51-176.13] | 74.34 [60.49-176.11] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.37 [1.37-1.45] | 29.00 [11.37-60.36] | 62.13 [43.31-130.43] | 62.12 [43.28-130.41] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 171.07 [147.52-226.91] | 778.39 [419.89-1370.45] | 1121.83 [592.53-2651.51] | 1121.81 [592.50-2651.49] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.69 [2.61-2.94] | 42.78 [39.02-80.90] | 75.48 [59.52-183.17] | 75.45 [59.50-183.16] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 780.08 [611.37-888.51] | 2388.36 [984.08-5526.81] | 3080.38 [1257.37-7731.23] | 3080.36 [1257.34-7731.22] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 4583.92 [3157.68-5519.07] | 6905.68 [5134.95-20960.76] | 7417.48 [5364.12-22818.63] | 7417.46 [5364.10-22818.62] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 109% across trials (max-min as % of median). NOT stable: tighten the environment before trusting small improvements.
