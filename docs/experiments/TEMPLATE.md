# Experiment NN: short title

Copy this file to `docs/experiments/NN-short-name.md`. Fill in sections 1 and 2 **before**
running anything, and commit them, so the git history proves the prediction came first.

## 1. Hypothesis (write before running)

- **Symptom:** what you see in the baseline. Name the transaction and the number, for example
  "`stand_queue` p95 is 70 ms at 1x, and `pg_stat_statements` shows it as the top query by total time".
- **Cause I suspect:** what the plan in `results/baseline/plans.txt` shows, and why it is slow.
- **Change:** the one thing you will change (SQL file, query edit in `loadgen/workload.py`, or a
  config setting).
- **Prediction:** a number someone could prove wrong, for example "`stand_queue` p95 at 1x drops
  below 5 ms; no other transaction gets more than 10% slower".
- **Why I expect that:** one or two sentences of reasoning.

## 2. Method

```bash
# the change, applied to a fresh copy of the snapshot before every trial
python loadgen/bench.py --name expNN-short-name --load 1,10 --apply experiments/expNN.sql
python loadgen/compare.py results/baseline results/expNN-short-name --out docs/experiments/NN-table.md
```

- Baseline compared against: `results/baseline` (commit ...)
- Anything else that differs from the baseline: should be nothing.

## 3. Result

Paste or link the comparison table. Quote only the rows that matter for the prediction.

| transaction | metric | baseline | experiment | change | verdict |
|---|---|---|---|---|---|

Plan before (from `results/baseline/plans.txt`):

```
...
```

Plan after (from `results/expNN-short-name/plans.txt`):

```
...
```

## 4. Explanation

Was the prediction right? Explain using the plans (node types, rows estimated vs actual,
buffers) and `pg_stat_statements` (calls, mean time, blocks read). If it was wrong, say what
you misunderstood. Wrong predictions are the most valuable part of the report.

## 5. Side effects and follow-ups

- Write cost (did `place_order` or `advance_order_status` get slower because of index maintenance?)
- Size (`pg_total_relation_size` before and after, in `trial-*/summary.json` under `db_after.tables`)
- What this suggests trying next
