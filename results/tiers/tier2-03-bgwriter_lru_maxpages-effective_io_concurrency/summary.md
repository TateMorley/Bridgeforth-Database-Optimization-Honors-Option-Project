# tier2-03-bgwriter_lru_maxpages-effective_io_concurrency

- Started: 2026-12-12T21:48:21+00:00  commit `37b16a3` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 2 (limits in tiers/tier2.json), attempt attempts/tier2/03-bgwriter_lru_maxpages-effective_io_concurrency.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.76 [0.76-0.77] | 3.64 [3.58-3.68] | 47.08 [46.98-49.94] | 47.06 [46.96-49.92] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.71 [0.71-0.72] | 0.90 [0.89-0.91] | 1.08 [1.06-1.10] | 1.04 [1.03-1.06] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.71 [0.71-0.71] | 0.89 [0.89-0.89] | 1.08 [1.05-1.11] | 1.06 [1.02-1.07] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.02 [3.00-3.02] | 4.58 [4.27-4.84] | 10.44 [8.70-10.73] | 10.43 [8.68-10.70] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.33 [1.33-1.34] | 2.46 [2.06-2.79] | 7.99 [7.58-8.30] | 7.97 [7.57-8.29] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 46.70 [46.43-48.91] | 53.15 [52.04-55.43] | 62.07 [57.37-64.21] | 62.05 [57.35-64.19] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.52 [2.50-2.58] | 6.01 [3.55-6.31] | 9.09 [7.03-9.15] | 9.07 [7.01-9.14] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 73.91 [72.13-75.72] | 83.66 [79.81-85.91] | 95.53 [80.91-101.14] | 95.50 [80.90-101.12] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 1181.13 [1175.53-1203.91] | 1270.47 [1254.97-1466.38] | 1303.46 [1289.18-2758.87] | 1303.44 [1289.16-2758.86] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 3% across trials (max-min as % of median). Stable enough to tune against.
