# tier2-02-work_mem-checkpoint_completion_target

- Started: 2026-12-12T02:34:22+00:00  commit `45fb50e` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 2 (limits in tiers/tier2.json), attempt attempts/tier2/02-work_mem-checkpoint_completion_target.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.76 [0.76-0.76] | 3.54 [3.46-3.64] | 48.17 [44.78-48.33] | 48.11 [44.77-48.31] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.71 [0.71-0.72] | 0.89 [0.88-0.91] | 1.06 [1.06-1.12] | 1.03 [1.02-1.08] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.71 [0.70-0.71] | 0.88 [0.87-0.88] | 1.05 [1.03-1.08] | 1.01 [1.00-1.05] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.99 [2.96-2.99] | 4.12 [4.08-4.59] | 9.47 [9.44-50.81] | 9.45 [9.41-50.79] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.34 [1.33-1.34] | 2.13 [1.71-2.96] | 8.49 [6.68-49.88] | 8.47 [6.67-49.85] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 44.72 [44.42-47.70] | 53.38 [52.70-59.71] | 62.87 [57.93-75.50] | 62.85 [57.91-75.49] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.56 [2.53-2.59] | 4.03 [3.98-6.97] | 9.77 [8.43-10.56] | 9.74 [8.41-10.54] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 158.95 [156.47-159.97] | 218.46 [165.43-222.40] | 243.56 [210.96-258.71] | 243.54 [210.88-258.69] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 1188.91 [1144.32-1346.87] | 1979.25 [1311.16-3375.06] | 2891.74 [1312.13-3479.51] | 2891.73 [1312.11-3479.49] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 5% across trials (max-min as % of median). Stable enough to tune against.
