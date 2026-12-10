# tier4-00-default

- Started: 2026-12-10T03:46:30+00:00  commit `4a0b59a` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 4 (limits in tiers/tier4.json), attempt attempts/tier4/00-default.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.87 [0.84-0.88] | 3.63 [3.53-3.64] | 36.37 [36.12-37.86] | 36.35 [36.10-37.84] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.81 [0.77-0.81] | 1.04 [1.03-1.04] | 1.21 [1.18-1.21] | 1.17 [1.15-1.18] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.80 [0.76-0.80] | 1.02 [1.02-1.03] | 1.18 [1.17-1.18] | 1.14 [1.13-1.14] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.08 [3.07-3.09] | 4.45 [4.09-4.48] | 7.17 [4.93-9.80] | 7.14 [4.91-9.77] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.43 [1.41-1.44] | 2.28 [1.83-2.29] | 5.29 [2.91-8.22] | 5.27 [2.90-8.21] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 35.94 [35.74-37.11] | 40.38 [39.94-41.76] | 44.10 [41.54-70.47] | 44.08 [41.52-70.44] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.63 [2.59-2.63] | 4.57 [3.27-4.89] | 6.39 [4.52-7.15] | 6.37 [4.50-7.13] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 53.78 [53.07-54.87] | 60.37 [60.02-60.42] | 61.14 [61.09-69.68] | 61.12 [61.07-69.65] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 557.08 [552.31-565.53] | 586.78 [570.18-702.60] | 597.44 [577.97-736.37] | 597.42 [577.96-736.34] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 3% across trials (max-min as % of median). Stable enough to tune against.
