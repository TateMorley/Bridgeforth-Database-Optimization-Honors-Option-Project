# tier4-03-bgwriter_lru_maxpages-effective_io_concurrency

- Started: 2026-12-12T21:05:46+00:00  commit `37b16a3` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 4 (limits in tiers/tier4.json), attempt attempts/tier4/03-bgwriter_lru_maxpages-effective_io_concurrency.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.76 [0.76-0.76] | 3.54 [3.52-3.64] | 34.87 [34.82-35.08] | 34.84 [34.80-35.06] | 0 [0-0] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.71 [0.71-0.71] | 0.91 [0.91-0.91] | 1.10 [1.07-1.11] | 1.06 [1.04-1.07] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.71 [0.70-0.71] | 0.89 [0.88-0.90] | 1.09 [1.05-1.09] | 1.05 [1.01-1.05] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 2.97 [2.96-3.03] | 4.39 [4.26-4.78] | 8.75 [7.09-9.74] | 8.73 [7.07-9.72] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.34 [1.33-1.34] | 2.32 [2.21-2.86] | 8.15 [4.54-8.56] | 8.13 [4.50-8.54] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 34.48 [33.97-34.71] | 39.32 [38.81-39.85] | 42.41 [41.41-43.96] | 42.40 [41.38-43.95] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.55 [2.47-2.57] | 4.72 [3.80-4.98] | 8.71 [6.11-9.76] | 8.66 [6.09-9.74] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 52.10 [51.38-52.53] | 56.55 [56.19-61.94] | 58.27 [57.56-64.66] | 58.25 [57.53-64.63] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 948.71 [945.12-954.09] | 980.74 [974.42-1028.56] | 983.90 [981.79-1042.40] | 983.88 [981.77-1042.37] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 4% across trials (max-min as % of median). Stable enough to tune against.
