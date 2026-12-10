# tier2-00-default

- Started: 2026-12-10T04:29:03+00:00  commit `4a0b59a` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 2 (limits in tiers/tier2.json), attempt attempts/tier2/00-default.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.83 [0.81-0.84] | 3.72 [3.64-3.93] | 46.62 [46.52-50.47] | 46.60 [46.50-50.45] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.77 [0.77-0.78] | 1.02 [0.99-1.07] | 1.18 [1.16-1.70] | 1.14 [1.12-1.63] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.77 [0.76-0.77] | 1.02 [0.98-1.05] | 1.19 [1.13-1.59] | 1.14 [1.10-1.52] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.12 [3.11-3.16] | 4.88 [4.53-5.31] | 11.35 [10.38-15.37] | 11.33 [10.37-15.36] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.41 [1.40-1.43] | 2.28 [2.02-3.26] | 8.70 [7.85-9.47] | 8.67 [7.83-9.46] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 45.61 [45.47-49.92] | 55.35 [53.00-57.22] | 71.77 [70.40-74.13] | 71.74 [70.37-74.10] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.62 [2.60-2.63] | 4.54 [3.48-5.01] | 10.03 [8.24-10.71] | 10.01 [8.22-10.68] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 160.50 [160.24-170.08] | 200.84 [195.31-227.97] | 251.59 [240.94-280.98] | 251.56 [240.87-280.97] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 1249.38 [1222.24-1287.87] | 1603.11 [1431.89-3268.74] | 2987.50 [1472.12-3318.34] | 2987.48 [1472.10-3318.32] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 8% across trials (max-min as % of median). Stable enough to tune against.
