# smoke

- Started: 2026-11-20T01:10:12+00:00  commit `fcc1614`
- Postgres: 16.16
- Host: AMD Ryzen 7 9850X3D 8-Core Processor, 16 logical CPUs, 31.1 GB RAM, Windows-11-10.0.26200-SP0
- Trials: 2 x (10 s warm-up + 30 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (55.6 tx/s target)

Throughput 55.3 [54.8-55.9] tx/s, client lag p99 15.4 [15.3-15.4] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 1660 [1643-1677] | 8.20 [8.19-8.21] | 15.87 [15.84-15.89] | 44.26 [41.50-47.03] | 34.19 [32.19-36.19] | 0 [0-0] | 0 [0-0] |
| browse_menu | 648 [609-686] | 7.85 [7.63-8.08] | 14.93 [14.88-14.98] | 15.87 [15.85-15.89] | 0.78 [0.68-0.88] | 0 [0-0] | 0 [0-0] |
| check_order_status | 480 [470-491] | 7.52 [7.37-7.67] | 14.78 [14.70-14.86] | 15.73 [15.59-15.87] | 0.73 [0.72-0.73] | 0 [0-0] | 0 [0-0] |
| place_order | 266 [263-270] | 8.70 [8.39-9.01] | 15.88 [15.81-15.96] | 16.62 [16.42-16.82] | 2.52 [2.27-2.77] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 182 [169-194] | 7.46 [7.43-7.49] | 14.96 [14.96-14.97] | 15.86 [15.69-16.03] | 1.64 [1.58-1.70] | 0 [0-0] | 0 [0-0] |
| stand_queue | 48 [47-49] | 39.62 [38.47-40.77] | 76.84 [46.43-107.26] | 92.71 [48.53-136.89] | 80.59 [36.67-124.52] | 0 [0-0] | 0 [0-0] |
| restock | 28 [26-31] | 9.27 [9.22-9.32] | 15.14 [15.08-15.21] | 15.56 [15.42-15.70] | 2.76 [2.70-2.83] | 0 [0-0] | 0 [0-0] |
| sales_report | 8 [6-9] | 52.35 [50.18-54.52] | 59.87 [58.35-61.40] | 60.33 [58.98-61.68] | 47.42 [47.22-47.62] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 0% across trials (max-min as % of median). Stable enough to tune against.
