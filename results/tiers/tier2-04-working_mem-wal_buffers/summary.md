# tier2-04-working_mem-wal_buffers

- Started: 2026-12-13T06:53:43+00:00  commit `16b229d` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 2 (limits in tiers/tier2.json), attempt attempts/tier2/04-working_mem-wal_buffers.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.75 [0.75-0.75] | 3.69 [3.61-3.75] | 46.04 [44.93-49.13] | 46.02 [44.91-49.11] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.71 [0.70-0.71] | 0.88 [0.87-0.88] | 1.04 [1.03-1.06] | 1.01 [1.00-1.03] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.70 [0.70-0.70] | 0.86 [0.86-0.87] | 1.02 [1.01-1.03] | 1.00 [0.99-1.00] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.98 [2.97-3.00] | 5.41 [4.74-5.85] | 10.61 [10.32-14.11] | 10.60 [10.30-14.10] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.32 [1.32-1.33] | 3.75 [3.08-3.92] | 8.49 [7.70-9.44] | 8.47 [7.67-9.41] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 45.01 [44.39-48.57] | 53.97 [48.60-57.10] | 72.34 [53.00-83.79] | 72.32 [52.97-83.76] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.52 [2.50-2.58] | 6.92 [4.77-8.04] | 9.94 [8.37-17.89] | 9.93 [8.35-17.88] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 156.35 [154.50-158.81] | 207.19 [177.39-220.33] | 243.56 [193.81-277.46] | 243.54 [193.79-277.44] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 1176.27 [1170.44-1205.04] | 1279.65 [1245.20-3245.99] | 1292.60 [1274.91-3329.99] | 1292.58 [1274.89-3329.97] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 4% across trials (max-min as % of median). Stable enough to tune against.
