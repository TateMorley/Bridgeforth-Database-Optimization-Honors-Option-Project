#!/usr/bin/env python3
"""Turn the loaded history into a game in progress, then snapshot it.

Run once after datagen (and again whenever you reload data):

    python datagen/generate.py --scale 1.0 --truncate
    python loadgen/prepare.py

Why this exists: datagen loads finished history, so every order is already picked up and
there is nothing for the kitchen to work on. This script

  1. adds one "live" game (the game the benchmark plays out),
  2. stocks every stand's inventory so place_order has something to sell,
  3. seeds open orders (placed / preparing / ready) so the stand queue and status polling
     have work from the first second,
  4. VACUUM ANALYZEs, and
  5. copies the whole database to a snapshot database (default concessions_golden).

The benchmark harness restores a fresh copy of the snapshot before EVERY trial, so every trial
starts from byte-identical data, and growth or bloat from one trial cannot leak into the next.
Schema changes for experiments are applied to the fresh copy (bench.py --apply), never here,
so the snapshot always stays the unmodified baseline.
"""
from __future__ import annotations

import argparse
import asyncio
import random
import sys
from datetime import date

import asyncpg

from workload import LIVE_GAME_OPPONENT, Zipf

DEFAULT_DSN = "postgresql://concessions:concessions@localhost:5432/concessions"
LIVE_GAME_DATE = date(2026, 9, 5)
FINISHED_STOCK = 5000          # units of each item at each stand
RAW_STOCK = 10_000_000         # raw goods are effectively unlimited; restock is the bottleneck


async def prepare(args):
    rng = random.Random(args.seed)
    conn = await asyncpg.connect(args.dsn)
    try:
        if not await conn.fetchval("SELECT count(*) FROM orders"):
            sys.exit("No orders loaded. Run datagen/generate.py first.")

        old = await conn.fetchval("SELECT game_id FROM games WHERE opponent = $1", LIVE_GAME_OPPONENT)
        async with conn.transaction():
            if old is not None:  # idempotent: remove a previous live game and its orders
                print(f"removing previous live game {old}")
                await conn.execute("DELETE FROM order_status_history WHERE order_id IN "
                                   "(SELECT order_id FROM orders WHERE game_id = $1)", old)
                await conn.execute("DELETE FROM order_items WHERE order_id IN "
                                   "(SELECT order_id FROM orders WHERE game_id = $1)", old)
                await conn.execute("DELETE FROM orders WHERE game_id = $1", old)
                await conn.execute("DELETE FROM games WHERE game_id = $1", old)

            game_id = await conn.fetchval(
                "INSERT INTO games (game_date, opponent, attendance) VALUES ($1, $2, 25000) "
                "RETURNING game_id", LIVE_GAME_DATE, LIVE_GAME_OPPONENT)
            await conn.execute("UPDATE stand_inventory_finished SET qty_ready = $1", FINISHED_STOCK)
            await conn.execute("UPDATE stand_inventory_raw SET qty_on_hand = $1", RAW_STOCK)

            # Seed open orders through the normal path so the status triggers write history.
            stands = [r["stand_id"] for r in await conn.fetch("SELECT stand_id FROM stands ORDER BY stand_id")]
            price = {r["item_id"]: r["price_cents"] for r in await conn.fetch("SELECT item_id, price_cents FROM menu_items")}
            sold = {s: [] for s in stands}
            for r in await conn.fetch("SELECT stand_id, item_id FROM stand_menu ORDER BY stand_id, item_id"):
                sold[r["stand_id"]].append(r["item_id"])
            stand_z = Zipf(len(stands), 0.8)
            n_cust = await conn.fetchval("SELECT max(customer_id) FROM customers")
            for i in range(args.open_orders):
                s = stands[stand_z.sample(rng)]
                items = rng.sample(sold[s], k=min(len(sold[s]), rng.choice([1, 2, 2, 3, 3, 4])))
                mobile = rng.random() < 0.35
                lines = [(it, 1 if rng.random() < 0.7 else rng.randint(2, 4)) for it in sorted(items)]
                total = sum(q * price[it] for it, q in lines)
                oid = await conn.fetchval(
                    "INSERT INTO orders (game_id, stand_id, customer_id, channel, total_cents, placed_at) "
                    "VALUES ($1, $2, $3, $4, $5, now() - make_interval(secs => $6)) RETURNING order_id",
                    game_id, s, rng.randint(1, n_cust) if mobile else None,
                    "mobile" if mobile else "walkup", total, float(args.open_orders - i))
                await conn.executemany(
                    "INSERT INTO order_items (order_id, line_no, item_id, qty, unit_price_cents) "
                    "VALUES ($1, $2, $3, $4, $5)",
                    [(oid, n, it, q, price[it]) for n, (it, q) in enumerate(lines, start=1)])
                r = rng.random()  # oldest orders are furthest along
                target = ["preparing", "ready"] if r < 0.2 else (["preparing"] if r < 0.5 else [])
                for st in target:
                    await conn.execute("UPDATE orders SET status = $2 WHERE order_id = $1", oid, st)

        print(f"live game {game_id}: {args.open_orders} open orders seeded, inventory stocked")
        await conn.execute("VACUUM ANALYZE")
        dbname = await conn.fetchval("SELECT current_database()")
    finally:
        await conn.close()

    admin = await asyncpg.connect(args.dsn, database="postgres")
    try:
        await admin.execute(f'DROP DATABASE IF EXISTS "{args.snapshot}" WITH (FORCE)')
        # FILE_COPY copies the data files directly; much faster than WAL_LOG for a big database
        await admin.execute(f'CREATE DATABASE "{args.snapshot}" TEMPLATE "{dbname}" STRATEGY FILE_COPY')
        size = await admin.fetchval(f"SELECT pg_size_pretty(pg_database_size('{args.snapshot}'))")
    finally:
        await admin.close()
    print(f"snapshot saved as database {args.snapshot} ({size})")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dsn", default=DEFAULT_DSN, help="the database datagen loaded")
    p.add_argument("--snapshot", default="concessions_golden", help="name of the snapshot database")
    p.add_argument("--open-orders", type=int, default=1500)
    p.add_argument("--seed", type=int, default=374)
    asyncio.run(prepare(p.parse_args()))


if __name__ == "__main__":
    main()
