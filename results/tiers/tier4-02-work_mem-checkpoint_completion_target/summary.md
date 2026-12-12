# tier4-02-work_mem-checkpoint_completion_target

- Started: 2026-12-12T01:51:48+00:00  commit `45fb50e` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 4 (limits in tiers/tier4.json), attempt attempts/tier4/02-work_mem-checkpoint_completion_target.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.76 [0.76-0.78] | 3.62 [3.62-3.95] | 35.88 [34.90-37.21] | 35.87 [34.89-37.19] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.71 [0.71-0.72] | 0.90 [0.89-0.95] | 1.06 [1.04-1.20] | 1.02 [1.01-1.15] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.71 [0.70-0.72] | 0.88 [0.88-0.94] | 1.06 [1.03-1.16] | 1.02 [1.00-1.10] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.00 [2.99-3.04] | 4.60 [4.35-5.94] | 6.71 [6.51-9.32] | 6.70 [6.49-9.30] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.35 [1.35-1.38] | 2.70 [2.50-4.38] | 6.47 [4.74-7.32] | 6.41 [4.71-7.30] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 35.09 [34.46-36.49] | 40.81 [39.17-41.80] | 43.92 [41.20-58.04] | 43.90 [41.19-58.00] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.62 [2.53-2.65] | 4.75 [3.64-5.38] | 5.46 [4.76-6.99] | 5.44 [4.73-6.97] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 53.12 [52.37-54.40] | 57.42 [56.99-61.15] | 60.42 [58.99-62.56] | 60.40 [58.97-62.54] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 951.03 [934.03-962.78] | 1001.97 [953.01-1102.48] | 1008.07 [960.33-1141.97] | 1008.05 [960.31-1141.94] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 9% across trials (max-min as % of median). Stable enough to tune against.
