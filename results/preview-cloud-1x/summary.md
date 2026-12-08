# preview-cloud-1x

- Started: 2026-11-19T23:36:45+00:00  commit `11b0181` (uncommitted changes)
- Postgres: 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1)
- Host: Linux-6.18.44-fc-v653-x86_64-with-glibc2.39, 2 CPUs
- Trials: 3 x (30 s warm-up + 90 s measured), pool 40
- Applied: nothing (baseline schema)
- Planted: none
- Skew: s_item=1.1 s_stand=0.8 s_customer=0.9

> PREVIEW ONLY: run on a 2-CPU cloud workspace with native Postgres 16.15, not the pinned benchmark machine. Shows the harness working; not for the report.

Latency is measured from the intended send time (includes queueing). Cells are median across trials [min-max], in milliseconds.

## 1x load (55.6 tx/s target)

Throughput 56.0 [54.7-56.2] tx/s, client lag p99 5.3 [5.1-5.4] ms, error rate 0.0000 [0.0000-0.0000]

| transaction | req/trial | p50 | p95 | p99 | service p99 | errors | out of stock |
|---|---|---|---|---|---|---|---|
| **overall** | 5037 [4925-5061] | 2.28 [2.27-2.33] | 12.29 [11.37-12.71] | 53.92 [53.19-62.31] | 52.72 [52.01-61.54] | 0 [0-0] | 0 [0-0] |
| browse_menu | 1989 [1895-2043] | 1.99 [1.95-1.99] | 4.59 [3.96-4.81] | 11.86 [11.18-12.04] | 8.24 [8.23-9.36] | 0 [0-0] | 0 [0-0] |
| check_order_status | 1516 [1504-1519] | 1.96 [1.95-1.97] | 4.09 [3.74-4.73] | 11.20 [10.76-11.88] | 8.27 [8.25-8.43] | 0 [0-0] | 0 [0-0] |
| place_order | 771 [742-773] | 4.36 [4.35-4.37] | 10.70 [10.43-12.34] | 19.48 [18.28-20.36] | 16.83 [15.33-17.35] | 0 [0-0] | 0 [0-0] |
| advance_order_status | 500 [490-526] | 2.95 [2.91-3.02] | 8.75 [7.29-9.03] | 15.38 [13.91-16.12] | 11.70 [10.49-12.27] | 0 [0-0] | 0 [0-0] |
| stand_queue | 153 [147-155] | 46.21 [46.18-46.72] | 77.40 [68.38-84.41] | 91.53 [86.59-98.64] | 90.98 [81.60-95.79] | 0 [0-0] | 0 [0-0] |
| restock | 83 [68-85] | 4.13 [3.95-4.19] | 9.56 [9.34-13.28] | 19.68 [15.31-19.94] | 16.25 [12.43-18.70] | 0 [0-0] | 0 [0-0] |
| sales_report | 25 [13-26] | 71.83 [70.24-78.02] | 104.32 [91.95-104.79] | 113.18 [105.96-128.84] | 112.12 [100.84-128.20] | 0 [0-0] | 0 [0-0] |

Stability: overall p95 varies 11% across trials (max-min as % of median). Stable enough to tune against.
