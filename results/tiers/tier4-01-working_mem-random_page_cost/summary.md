# tier4-01-working_mem-random_page_cost

- Started: 2026-12-10T23:18:33+00:00  commit `170ee07` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 4 (limits in tiers/tier4.json), attempt attempts/tier4/01-working_mem-random_page_cost.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.76 [0.75-0.76] | 3.54 [3.53-3.61] | 35.31 [35.24-36.77] | 35.30 [35.14-36.75] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.71 [0.70-0.71] | 0.91 [0.90-0.92] | 1.09 [1.09-1.11] | 1.06 [1.05-1.08] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.70 [0.70-0.71] | 0.90 [0.89-0.91] | 1.09 [1.08-1.11] | 1.06 [1.05-1.07] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.93 [2.92-3.00] | 4.55 [4.40-4.55] | 10.60 [9.84-10.97] | 10.29 [9.83-10.96] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.32 [1.32-1.33] | 2.34 [2.21-2.76] | 8.60 [7.93-12.26] | 8.57 [7.87-12.24] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 34.84 [34.66-35.99] | 40.59 [39.18-41.13] | 43.77 [42.68-44.50] | 43.75 [42.65-44.48] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.48 [2.45-2.54] | 4.97 [4.92-5.37] | 9.32 [8.97-9.60] | 9.30 [8.94-9.59] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 53.01 [52.74-54.04] | 60.00 [58.65-62.29] | 62.19 [61.05-72.80] | 62.17 [61.03-72.75] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 902.29 [899.67-961.36] | 976.04 [956.40-1055.25] | 988.02 [964.72-1056.50] | 988.00 [964.69-1056.48] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 2% across trials (max-min as % of median). Stable enough to tune against.
