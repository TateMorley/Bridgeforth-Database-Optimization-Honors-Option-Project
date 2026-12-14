# tier1-04-working_mem-wal_buffers

- Started: 2026-12-13T07:15:04+00:00  commit `16b229d` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 1 (limits in tiers/tier1.json), attempt attempts/tier1/04-working_mem-wal_buffers.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [54.5-55.1] tx/s, client lag p99 0.0 [0.0-0.0] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.77 [0.77-0.79] | 43.84 [24.48-65.14] | 270.79 [167.72-423.39] | 270.77 [167.69-423.37] | 0 [0-1] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.72 [0.72-0.74] | 17.43 [1.07-38.87] | 56.24 [42.55-74.72] | 56.23 [42.54-74.70] | 0 [0-0] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.72 [0.72-0.74] | 14.83 [1.31-43.32] | 58.87 [38.48-72.96] | 58.86 [38.47-72.93] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.28 [3.24-3.76] | 53.81 [36.26-84.88] | 84.03 [62.55-183.95] | 84.02 [62.54-183.92] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.35 [1.34-1.48] | 41.19 [14.36-61.68] | 74.19 [49.40-115.72] | 74.17 [49.38-115.70] | 0 [0-0] | 0 [0-0] |
| stand_queue | 246 [223-272] | 196.20 [150.31-292.37] | 918.04 [483.49-1479.13] | 1270.38 [580.15-2563.96] | 1270.35 [580.13-2563.94] | 0 [0-0] | 0 [0-0] |
| restock | 248 [220-251] | 2.71 [2.66-2.82] | 50.10 [24.20-72.49] | 78.22 [55.43-149.01] | 78.20 [55.42-148.99] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 820.63 [633.00-1040.69] | 3426.74 [944.46-5096.96] | 4094.95 [1397.53-6870.46] | 4094.93 [1397.50-6870.45] | 0 [0-0] | 0 [0-0] |
| season_report | 19 [13-29] | 4549.97 [3372.18-7097.19] | 11055.99 [4771.59-20547.56] | 14210.29 [4785.77-22687.59] | 14210.27 [4785.74-22687.56] | 0 [0-1] | 0 [0-0] |

Stability: overall p95 varies 93% across trials (max-min as % of median). NOT stable: tighten the environment before trusting small improvements.
