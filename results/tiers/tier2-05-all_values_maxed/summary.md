# tier2-05-all_values_maxed

- Started: 2026-12-14T03:46:58+00:00  commit `a2ca59b` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 2 (limits in tiers/tier2.json), attempt attempts/tier2/05-all_values_maxed.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.83 [0.82-0.83] | 3.66 [3.63-3.74] | 48.55 [47.22-50.63] | 48.53 [47.20-50.61] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.76 [0.75-0.77] | 1.01 [1.00-1.07] | 1.17 [1.16-1.30] | 1.14 [1.12-1.25] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.75 [0.75-0.76] | 1.00 [0.99-1.04] | 1.15 [1.14-1.25] | 1.10 [1.10-1.19] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.03 [3.01-3.11] | 5.10 [4.70-5.63] | 10.83 [10.53-12.76] | 10.80 [10.51-12.74] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.42 [1.41-1.43] | 3.00 [2.15-3.62] | 8.26 [6.77-8.44] | 8.23 [6.76-8.40] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 47.86 [46.62-49.66] | 56.69 [51.48-57.26] | 65.84 [61.07-77.68] | 65.81 [61.05-77.65] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.56 [2.54-2.57] | 6.61 [3.84-6.79] | 9.13 [6.49-9.82] | 9.11 [6.46-9.80] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 76.03 [75.43-76.84] | 93.45 [91.97-95.95] | 107.49 [99.20-109.56] | 107.36 [99.18-109.54] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 1208.13 [1182.00-1247.96] | 1398.68 [1262.80-1423.02] | 1462.73 [1271.67-1480.69] | 1462.70 [1271.64-1480.67] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 3% across trials (max-min as % of median). Stable enough to tune against.
