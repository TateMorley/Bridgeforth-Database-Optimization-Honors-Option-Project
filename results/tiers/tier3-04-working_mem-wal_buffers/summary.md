# tier3-04-working_mem-wal_buffers

- Started: 2026-12-13T06:32:27+00:00  commit `16b229d` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 3 (limits in tiers/tier3.json), attempt attempts/tier3/04-working_mem-wal_buffers.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.75 [0.75-0.75] | 3.58 [3.55-3.61] | 35.28 [35.26-35.80] | 35.27 [35.23-35.78] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.70 [0.70-0.70] | 0.88 [0.87-0.88] | 1.05 [1.03-1.08] | 1.02 [1.00-1.04] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.70 [0.70-0.70] | 0.87 [0.86-0.87] | 1.04 [1.02-1.05] | 1.00 [0.99-1.02] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.96 [2.94-2.97] | 4.72 [4.62-6.18] | 8.19 [7.51-10.41] | 8.17 [7.49-10.39] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.32 [1.31-1.33] | 2.97 [2.58-4.03] | 6.13 [5.81-8.12] | 6.10 [5.77-8.10] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 34.78 [34.77-35.01] | 45.92 [41.93-46.31] | 54.09 [50.71-71.00] | 54.06 [50.69-70.98] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.52 [2.52-2.55] | 5.22 [4.83-6.95] | 8.73 [8.21-10.64] | 8.71 [8.19-10.62] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 53.93 [52.73-54.51] | 75.49 [70.21-76.24] | 101.05 [84.27-109.19] | 100.95 [84.25-109.14] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 534.04 [522.65-541.13] | 597.57 [572.83-788.74] | 598.07 [584.27-852.10] | 598.05 [584.25-852.07] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 2% across trials (max-min as % of median). Stable enough to tune against.
