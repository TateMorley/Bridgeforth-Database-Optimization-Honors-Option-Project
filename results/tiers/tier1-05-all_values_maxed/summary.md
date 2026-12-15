# tier1-05-all_values_maxed

- Started: 2026-12-14T04:08:16+00:00  commit `a2ca59b` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 1 (limits in tiers/tier1.json), attempt attempts/tier1/05-all_values_maxed.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.86 [0.85-0.92] | 41.44 [26.38-71.13] | 274.49 [156.69-472.50] | 274.46 [156.67-472.47] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.78 [0.76-0.79] | 13.02 [1.30-49.60] | 51.13 [38.91-78.20] | 51.11 [38.89-78.18] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.77 [0.76-0.80] | 20.91 [1.68-48.84] | 56.06 [36.38-82.03] | 56.04 [36.36-82.01] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.31 [3.27-3.83] | 54.97 [37.30-110.93] | 83.97 [63.44-264.48] | 83.94 [63.40-264.46] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.48 [1.48-1.64] | 34.89 [21.43-73.74] | 73.41 [50.80-164.11] | 73.37 [50.78-164.08] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 196.81 [139.88-320.31] | 847.62 [458.15-1906.58] | 1269.19 [619.05-3581.73] | 1269.16 [619.03-3581.71] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.79 [2.65-3.16] | 43.30 [39.71-95.80] | 83.58 [66.62-165.73] | 83.56 [66.60-165.70] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 810.16 [619.39-1039.99] | 3210.48 [954.65-10579.06] | 3580.29 [1234.69-11390.48] | 3580.27 [1234.67-11390.47] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 3947.42 [3137.32-6458.89] | 9579.84 [4817.98-28667.24] | 11901.01 [5151.93-30649.41] | 11901.00 [5151.90-30649.39] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 108% across trials (max-min as % of median). NOT stable: tighten the environment before trusting small improvements.
