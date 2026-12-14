# tier4-04-working_mem-wal_buffers

- Started: 2026-12-13T06:11:10+00:00  commit `16b229d` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 4 (limits in tiers/tier4.json), attempt attempts/tier4/04-working_mem-wal_buffers.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.75 [0.75-0.76] | 3.53 [3.49-3.64] | 35.65 [35.17-36.85] | 35.63 [35.13-36.83] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.70 [0.70-0.71] | 0.88 [0.88-0.91] | 1.06 [1.06-1.07] | 1.02 [1.01-1.03] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.70 [0.70-0.71] | 0.90 [0.88-0.91] | 1.05 [1.04-1.08] | 1.02 [1.01-1.05] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.95 [2.93-2.97] | 4.41 [4.34-4.90] | 9.99 [9.41-10.00] | 9.97 [9.36-9.98] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.32 [1.31-1.34] | 2.27 [2.26-2.36] | 8.15 [6.90-8.48] | 8.13 [6.88-8.45] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 34.98 [34.77-36.32] | 41.12 [40.35-47.50] | 59.81 [44.02-63.85] | 59.79 [44.00-63.81] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.53 [2.50-2.55] | 4.87 [4.75-5.14] | 9.45 [8.92-9.52] | 9.43 [8.91-9.51] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 52.90 [51.84-54.70] | 60.62 [59.88-61.76] | 62.43 [61.39-64.59] | 62.41 [61.36-64.56] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 550.28 [546.13-561.24] | 589.10 [575.56-693.47] | 590.77 [577.76-734.39] | 590.75 [577.74-734.37] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 4% across trials (max-min as % of median). Stable enough to tune against.
