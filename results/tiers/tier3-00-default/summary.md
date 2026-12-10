# tier3-00-default

- Started: 2026-12-10T04:07:47+00:00  commit `4a0b59a` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 3 (limits in tiers/tier3.json), attempt attempts/tier3/00-default.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.84 [0.84-0.85] | 3.55 [3.51-3.66] | 36.61 [36.27-37.19] | 36.59 [36.25-37.17] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.78 [0.77-0.79] | 1.03 [1.01-1.05] | 1.21 [1.14-1.29] | 1.17 [1.10-1.25] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.77 [0.76-0.78] | 1.02 [1.00-1.04] | 1.18 [1.14-1.27] | 1.15 [1.12-1.22] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.05 [3.04-3.08] | 4.30 [4.05-4.34] | 8.26 [5.24-9.02] | 8.23 [5.22-8.99] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.41 [1.39-1.43] | 2.21 [1.83-2.33] | 5.62 [3.08-6.81] | 5.59 [3.06-6.80] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 35.84 [35.74-36.59] | 46.94 [42.12-49.44] | 59.48 [47.99-96.41] | 59.45 [47.95-96.38] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.58 [2.58-2.60] | 3.85 [3.35-4.03] | 6.67 [6.23-8.78] | 6.65 [6.21-8.75] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 55.76 [54.74-56.18] | 78.60 [70.53-88.55] | 97.20 [82.53-108.74] | 97.19 [82.51-108.72] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 543.49 [534.48-551.43] | 627.92 [566.17-758.82] | 629.49 [571.52-829.02] | 629.47 [571.50-828.99] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 4% across trials (max-min as % of median). Stable enough to tune against.
