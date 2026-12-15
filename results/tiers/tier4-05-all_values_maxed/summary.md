# tier4-05-all_values_maxed

- Started: 2026-12-14T03:04:23+00:00  commit `a2ca59b` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 4 (limits in tiers/tier4.json), attempt attempts/tier4/05-all_values_maxed.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.81 [0.81-0.82] | 3.57 [3.49-3.63] | 36.33 [35.33-37.34] | 36.31 [35.31-37.32] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.73 [0.73-0.74] | 1.01 [1.00-1.02] | 1.19 [1.18-1.20] | 1.15 [1.14-1.16] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.73 [0.72-0.73] | 0.99 [0.97-1.02] | 1.15 [1.12-1.19] | 1.12 [1.08-1.14] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.98 [2.95-3.00] | 4.70 [4.50-4.99] | 8.95 [6.89-9.90] | 8.93 [6.88-9.87] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.41 [1.39-1.41] | 2.77 [2.62-3.26] | 7.12 [4.44-8.24] | 7.11 [4.40-8.22] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 35.83 [35.00-36.62] | 41.48 [39.98-41.64] | 44.13 [42.12-44.94] | 44.12 [42.10-44.93] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.51 [2.51-2.54] | 4.65 [4.55-7.69] | 8.54 [6.04-9.23] | 8.46 [6.03-9.21] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 53.81 [53.56-54.75] | 61.40 [60.86-62.49] | 65.84 [63.12-65.93] | 65.82 [63.10-65.91] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 963.86 [962.78-981.97] | 1027.38 [1006.90-1051.87] | 1057.56 [1007.69-1096.01] | 1057.55 [1007.67-1095.99] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 4% across trials (max-min as % of median). Stable enough to tune against.
