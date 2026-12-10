# tier1-00-default

- Started: 2026-12-10T04:50:21+00:00  commit `4a0b59a` (uncommitted changes)
- Postgres: 16.16 (Ubuntu 16.16-0ubuntu0.24.04.1)
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26300-SP0
- Trials: 3 x (120 s warm-up + 300 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> tier 1 (limits in tiers/tier1.json), attempt attempts/tier1/00-default.conf

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (54.6 tx/s target)

Throughput 55.0 [43.2-55.1] tx/s, client lag p99 0.1 [0.1-0.1] ms, error rate 0.0000 [0.0000-0.0030]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 16487 [16352-16521] | 0.91 [0.89-89280.45] | 73.65 [48.08-232876.11] | 637.67 [364.07-241874.83] | 637.65 [364.05-240741.14] | 0 [0-45] | 0 [0-0] |
| browse_menu | 6665 [6610-6817] | 0.79 [0.79-86929.05] | 48.89 [16.88-231795.77] | 82.07 [55.78-241451.19] | 82.04 [55.75-240273.81] | 0 [0-1] | 0 [0-0] |
| check_order_status | 5015 [4921-5104] | 0.80 [0.80-87579.11] | 50.87 [14.99-232386.83] | 81.65 [52.59-241432.37] | 81.62 [52.57-240703.71] | 0 [0-0] | 0 [0-0] |
| place_order | 2518 [2505-2535] | 3.92 [3.60-96130.77] | 97.53 [65.88-233546.71] | 276.72 [205.77-241148.84] | 276.71 [205.74-240058.34] | 0 [0-1] | 0 [0-0] |
| advance_order_status | 1687 [1642-1699] | 1.62 [1.56-86938.34] | 71.35 [45.83-233754.19] | 346.39 [186.75-241987.84] | 346.37 [186.73-240200.58] | 0 [0-1] | 0 [0-0] |
| stand_queue | 246 [223-272] | 446.45 [210.04-156228.36] | 1932.35 [757.38-731279.63] | 3436.35 [985.62-754749.41] | 3436.33 [985.60-563639.52] | 0 [0-10] | 0 [0-0] |
| restock | 248 [220-251] | 3.24 [3.01-87127.73] | 95.95 [65.41-230459.20] | 238.01 [84.98-239315.80] | 237.98 [84.95-239315.79] | 0 [0-0] | 0 [0-0] |
| sales_report | 40 [37-44] | 2346.54 [1569.90-80556.60] | 11910.47 [3612.89-753158.32] | 12764.40 [3816.45-759071.51] | 12764.37 [3816.43-570348.31] | 0 [0-18] | 0 [0-0] |
| season_report | 19 [13-29] | 7274.20 [4044.69-199958.17] | 23366.37 [6815.99-657405.55] | 24811.86 [7157.06-726724.19] | 24811.83 [7157.04-531785.55] | 0 [0-14] | 0 [0-0] |

Stability: overall p95 varies 316128% across trials (max-min as % of median). NOT stable: tighten the environment before trusting small improvements.
