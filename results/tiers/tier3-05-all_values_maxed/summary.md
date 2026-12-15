# tier3-05-all_values_maxed

- Started: 2026-12-14T03:25:42+00:00  commit `a2ca59b` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 3 (limits in tiers/tier3.json), attempt attempts/tier3/05-all_values_maxed.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.0-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.83 [0.82-0.83] | 3.59 [3.55-3.62] | 36.00 [36.00-38.30] | 35.98 [35.98-38.27] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.75 [0.74-0.76] | 1.03 [1.02-1.03] | 1.21 [1.21-1.24] | 1.17 [1.17-1.19] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.75 [0.74-0.75] | 1.02 [1.01-1.02] | 1.20 [1.18-1.21] | 1.15 [1.14-1.16] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.01 [2.99-3.02] | 4.74 [4.60-4.87] | 9.72 [8.70-10.10] | 9.70 [8.67-10.08] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.41 [1.40-1.43] | 2.83 [2.80-3.56] | 7.35 [6.98-7.58] | 7.32 [6.96-7.57] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 35.54 [35.31-37.72] | 47.02 [41.71-48.66] | 64.49 [54.24-72.61] | 64.45 [54.22-72.60] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.56 [2.54-2.58] | 5.26 [4.01-5.81] | 8.31 [6.50-9.12] | 8.29 [6.48-9.10] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 54.96 [53.76-56.03] | 77.76 [72.22-83.01] | 96.98 [85.52-100.81] | 96.96 [85.39-100.78] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 549.84 [542.16-554.77] | 621.89 [603.83-786.98] | 634.12 [606.38-840.06] | 634.11 [606.37-840.03] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 2% across trials (max-min as % of median). Stable enough to tune against.
