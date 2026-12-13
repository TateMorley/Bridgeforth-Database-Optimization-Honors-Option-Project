# tier3-03-bgwriter_lru_maxpages-effective_io_concurrency

- Started: 2026-12-12T21:27:04+00:00  commit `37b16a3` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 3 (limits in tiers/tier3.json), attempt attempts/tier3/03-bgwriter_lru_maxpages-effective_io_concurrency.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.76 [0.76-0.76] | 3.45 [3.40-3.50] | 35.91 [35.08-36.78] | 35.89 [35.06-36.76] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.71 [0.71-0.71] | 0.91 [0.90-0.92] | 1.10 [1.09-1.12] | 1.06 [1.05-1.07] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.71 [0.71-0.71] | 0.89 [0.89-0.90] | 1.07 [1.06-1.08] | 1.04 [1.03-1.05] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.95 [2.93-2.99] | 4.10 [4.00-4.16] | 8.62 [4.80-9.27] | 8.60 [4.76-9.23] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.33 [1.33-1.33] | 1.85 [1.77-1.96] | 5.52 [3.02-6.86] | 5.50 [3.00-6.85] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 35.05 [34.76-36.03] | 46.51 [41.00-46.85] | 69.24 [46.99-77.21] | 69.21 [46.95-77.17] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.50 [2.47-2.53] | 3.65 [3.14-4.49] | 5.91 [4.39-9.22] | 5.89 [4.34-9.21] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 53.13 [53.02-54.47] | 72.84 [70.55-77.09] | 87.43 [79.75-91.02] | 87.41 [79.74-91.00] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 547.90 [543.59-550.53] | 626.94 [566.08-773.85] | 639.49 [568.91-824.98] | 639.48 [568.90-824.95] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 3% across trials (max-min as % of median). Stable enough to tune against.
