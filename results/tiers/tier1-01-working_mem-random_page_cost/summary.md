# tier1-01-working_mem-random_page_cost

- Started: 2026-12-11T00:22:24+00:00  commit `170ee07` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 1 (limits in tiers/tier1.json), attempt attempts/tier1/01-working_mem-random_page_cost.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.77 [0.76-0.79] | 33.62 [21.22-58.12] | 231.26 [143.82-389.15] | 231.23 [143.80-389.14] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.72 [0.71-0.73] | 5.51 [0.98-35.57] | 46.17 [33.21-72.80] | 46.15 [33.19-72.77] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.72 [0.71-0.73] | 3.26 [1.18-33.27] | 44.17 [34.88-70.71] | 44.16 [34.87-70.67] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.19 [3.10-3.46] | 45.29 [33.22-69.76] | 72.80 [56.63-176.65] | 72.78 [56.61-176.63] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.34 [1.34-1.40] | 28.26 [9.65-50.43] | 63.94 [47.37-98.40] | 63.93 [47.35-98.38] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 174.76 [133.26-205.68] | 657.70 [429.76-1387.63] | 901.39 [573.27-2663.21] | 901.37 [573.26-2663.19] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.64 [2.60-2.90] | 47.08 [27.79-74.58] | 76.60 [68.41-182.91] | 76.59 [68.39-182.89] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 757.71 [593.91-827.91] | 2307.20 [983.74-4763.05] | 2972.03 [1282.30-7343.87] | 2972.01 [1282.28-7343.85] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 3615.31 [3200.75-5065.35] | 6405.08 [4930.76-20970.90] | 6484.33 [5515.86-22824.40] | 6484.31 [5515.84-22824.38] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 110% across trials (max-min as % of median). NOT stable: tighten the environment before trusting small improvements.
