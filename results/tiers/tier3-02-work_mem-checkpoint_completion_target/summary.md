# tier3-02-work_mem-checkpoint_completion_target

- Started: 2026-12-12T02:13:05+00:00  commit `45fb50e` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 3 (limits in tiers/tier3.json), attempt attempts/tier3/02-work_mem-checkpoint_completion_target.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.76 [0.76-0.76] | 3.40 [3.38-3.43] | 35.75 [35.50-36.67] | 35.73 [35.48-36.65] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.71 [0.71-0.71] | 0.89 [0.89-0.92] | 1.09 [1.08-1.10] | 1.06 [1.04-1.07] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.71 [0.70-0.71] | 0.89 [0.87-0.90] | 1.07 [1.06-1.08] | 1.03 [1.01-1.04] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.93 [2.92-2.95] | 4.01 [3.95-4.02] | 5.50 [4.76-5.67] | 5.46 [4.75-5.66] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.33 [1.32-1.34] | 1.79 [1.78-1.83] | 3.17 [3.03-3.30] | 3.14 [3.00-3.28] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 35.06 [34.84-35.92] | 46.05 [42.48-47.04] | 68.89 [49.30-88.67] | 68.87 [49.28-88.66] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.49 [2.48-2.53] | 3.71 [3.30-3.90] | 4.39 [4.31-6.98] | 4.36 [4.29-6.96] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 52.51 [52.44-54.60] | 74.24 [72.46-75.03] | 88.42 [84.77-101.07] | 88.38 [84.74-101.05] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 541.08 [537.38-546.87] | 607.62 [571.91-807.92] | 619.61 [597.07-843.78] | 619.60 [597.05-843.75] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 1% across trials (max-min as % of median). Stable enough to tune against.
