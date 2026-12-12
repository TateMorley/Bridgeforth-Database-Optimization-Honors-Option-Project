# tier1-02-work_mem-checkpoint_completion_target

- Started: 2026-12-12T02:55:40+00:00  commit `45fb50e` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 1 (limits in tiers/tier1.json), attempt attempts/tier1/02-work_mem-checkpoint_completion_target.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.79 [0.78-0.82] | 50.77 [25.11-73.99] | 320.73 [162.04-531.68] | 320.72 [162.02-531.66] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.73 [0.73-0.75] | 24.31 [1.09-51.33] | 65.26 [40.68-84.11] | 65.25 [40.66-84.08] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.73 [0.73-0.75] | 17.69 [1.43-49.31] | 64.11 [40.49-84.01] | 64.09 [40.47-83.99] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.35 [3.19-3.66] | 62.39 [37.96-93.36] | 122.97 [66.62-381.64] | 122.95 [66.59-381.61] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.39 [1.37-1.47] | 44.24 [16.91-75.16] | 81.21 [55.34-160.51] | 81.19 [55.32-160.50] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 203.52 [146.40-328.34] | 1108.85 [540.45-1737.95] | 1618.67 [660.56-3606.85] | 1618.64 [660.54-3606.83] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.73 [2.64-3.00] | 46.97 [21.30-124.86] | 81.19 [56.57-255.16] | 81.17 [56.55-255.15] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 845.77 [646.17-1120.75] | 4265.13 [1018.63-8903.29] | 4425.50 [1258.85-11161.48] | 4425.48 [1258.84-11161.46] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 4395.60 [3200.37-5227.31] | 10694.02 [3870.45-26279.25] | 14132.50 [3989.64-28502.95] | 14132.48 [3989.63-28502.94] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 96% across trials (max-min as % of median). NOT stable: tighten the environment before trusting small improvements.
