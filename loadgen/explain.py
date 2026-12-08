#!/usr/bin/env python3
"""Capture EXPLAIN (ANALYZE, BUFFERS) for every workload query with representative parameters.

bench.py calls this automatically at the end of a run and writes results/<name>/plans.txt.
You can also run it by hand against any database:

    python loadgen/explain.py --dsn postgresql://concessions:concessions@localhost:5432/concessions_bench

Write statements are explained inside a transaction that is rolled back, so nothing changes.
"""
from __future__ import annotations

import argparse
import asyncio
from decimal import Decimal

import asyncpg

from workload import LIVE_GAME_OPPONENT, SQL

DEFAULT_DSN = "postgresql://concessions:concessions@localhost:5432/concessions_bench"


async def capture_plans(dsn: str, plants: set[str] | None = None) -> str:
    plants = plants or set()
    conn = await asyncpg.connect(dsn)
    out: list[str] = []
    try:
        live = await conn.fetchval("SELECT game_id FROM games WHERE opponent = $1", LIVE_GAME_OPPONENT)
        recent = await conn.fetchval(
            "SELECT max(order_id) FROM orders WHERE game_id = $1 AND channel = 'mobile'", live)
        hist_game = await conn.fetchval("SELECT max(game_id) FROM games WHERE game_id <> $1", live)
        hist_date = await conn.fetchval("SELECT game_date FROM games WHERE game_id = $1", hist_game)
        busiest_stand = 1  # Zipf rank 0

        cases = [
            ("browse_menu", SQL["browse_menu"], [busiest_stand]),
            ("check_order_status", SQL["check_order_status"], [recent]),
            ("stand_queue", SQL["stand_queue"], [busiest_stand]),
            ("sales_report", SQL["sales_report"], [hist_game]),
            ("season_report", SQL["season_report"], []),
            ("place_order: decrement inventory", SQL["place_decrement"], [busiest_stand, 1, 1]),
            ("place_order: insert order", SQL["place_insert_order"], [live, busiest_stand, None, "walkup", 500]),
            ("advance_order_status", SQL["advance"], [recent, "preparing", "placed"]),
            ("restock: lock raw", SQL["restock_lock_raw"], [busiest_stand, 1]),
        ]
        if "type_mismatch" in plants:
            cases.append(("check_order_status (PLANTED type_mismatch)",
                          SQL["check_order_status_type_mismatch"], [Decimal(recent)]))
        if "n_plus_one" in plants:
            cases.append(("check_order_status (PLANTED n_plus_one, per-line query)",
                          SQL["n1_line"], [recent, 1]))
        if "function_on_column" in plants:
            cases.append(("sales_report (PLANTED function_on_column)",
                          SQL["sales_report_function_on_column"], [hist_date]))

        for label, sql, params in cases:
            tr = conn.transaction()
            await tr.start()
            try:
                rows = await conn.fetch("EXPLAIN (ANALYZE, BUFFERS, COSTS, VERBOSE OFF) " + sql, *params)
            except Exception as e:  # noqa: BLE001
                rows = [{"QUERY PLAN": f"(could not explain: {e})"}]
            finally:
                await tr.rollback()
            out.append(f"=== {label} ===\nparams: {params}\n{sql.strip()}\n")
            out.append("\n".join(r["QUERY PLAN"] for r in rows) + "\n")
    finally:
        await conn.close()
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dsn", default=DEFAULT_DSN)
    p.add_argument("--plant", action="append", default=[])
    a = p.parse_args()
    print(asyncio.run(capture_plans(a.dsn, set(a.plant))))


if __name__ == "__main__":
    main()
