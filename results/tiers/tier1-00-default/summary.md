# tier1-00-default

- Started: 2026-12-10T01:49:19+00:00  commit `4a0b59a` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 1 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 1 (limits in tiers/tier1.json), attempt attempts/tier1/00-default.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 tx/s, client lag p99 0.1 ms, error rate 0.0000

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 | 0.90 | 67.45 | 489.62 | 489.59 | 0 | 0 |
| browse_menu | 6817 | 0.80 | 44.60 | 78.97 | 78.94 | 0 | 0 |
| check_order_status | 4921 | 0.80 | 39.93 | 78.91 | 78.89 | 0 | 0 |
| place_order | 2505 | 3.75 | 83.40 | 252.39 | 252.36 | 0 | 0 |
| advance_order_status | 1687 | 1.53 | 65.11 | 111.67 | 111.65 | 0 | 0 |
| stand_queue | 246 | 316.56 | 1617.03 | 2832.85 | 2832.82 | 0 | 0 |
| restock | 248 | 3.00 | 74.42 | 174.41 | 174.39 | 0 | 0 |
| sales_report | 44 | 1817.36 | 10289.30 | 11269.07 | 11269.04 | 0 | 0 |
| season_report | 19 | 6379.18 | 22118.18 | 22549.35 | 22549.33 | 0 | 0 |
