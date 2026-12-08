#!/usr/bin/env python3
"""Synthetic data generator for the concessions database.

Loads several seasons of home-game history so the big tables reach the millions of
rows described in docs/workload-design.md section 2.

    python datagen/generate.py --scale 0.1 --truncate     # development size
    python datagen/generate.py --scale 1.0 --truncate     # full benchmark size

Design notes
------------
* Deterministic: one seeded random.Random, no wall-clock input. The same --seed and
  --scale always produce the same rows, so every benchmark starts from identical data.
* The status-change triggers (migration 002) are bypassed with
  session_replication_role = replica. That also skips FK checks during the bulk load, so
  this script is responsible for keeping keys consistent. verify() checks that afterwards.
* order_status_history rows are written here, not by the trigger.
* Rows are streamed to Postgres with COPY, one game at a time, so memory stays flat.
* Only the standard library plus asyncpg is needed.
"""
from __future__ import annotations

import argparse
import asyncio
import bisect
import itertools
import random
import sys
import time
from datetime import date, datetime, timedelta, timezone

import asyncpg

DEFAULT_DSN = "postgresql://concessions:concessions@localhost:5432/concessions"

# ----------------------------------------------------------------------------------
# Reference data. Tiny and hand-written so it is easy to explain and to defend.
# ----------------------------------------------------------------------------------

# (name, level, kind)  6 stands on level 1, 4 on level 2
STANDS = [
    ("Gate A Grill", 1, "food"),
    ("Gate B Grill", 1, "food"),
    ("East Concourse Mixed", 1, "mixed"),
    ("West Concourse Mixed", 1, "mixed"),
    ("South Snack Shack", 1, "snack"),
    ("North Brew Corner", 1, "beer"),
    ("Upper East Snacks", 2, "snack"),
    ("Upper West Grill", 2, "food"),
    ("Upper Brew House", 2, "beer"),
    ("Upper Mixed", 2, "mixed"),
]

# (name, category, price_cents, is_alcohol)  ordered roughly by popularity (Zipf rank)
MENU = [
    ("Bottled Water", "drink", 400, False),
    ("Hot Dog", "hot food", 500, False),
    ("Soft Drink", "drink", 450, False),
    ("Popcorn", "snack", 450, False),
    ("Soft Pretzel", "snack", 550, False),
    ("Draft Beer", "beer", 900, True),
    ("Cheeseburger", "hot food", 900, False),
    ("Nachos", "hot food", 800, False),
    ("Chicken Tenders", "hot food", 1100, False),
    ("French Fries", "snack", 600, False),
    ("Candy", "snack", 400, False),
    ("Hot Chocolate", "drink", 450, False),
    ("Seltzer", "beer", 850, True),
    ("Pizza Slice", "hot food", 700, False),
    ("Peanuts", "snack", 500, False),
    ("Lemonade", "drink", 500, False),
    ("Bratwurst", "hot food", 850, False),
    ("Cookie", "snack", 350, False),
    ("Premium Beer", "beer", 1100, True),
    ("Coffee", "drink", 400, False),
]

# (name, unit)
INGREDIENTS = [
    ("Hot dog buns", "each"), ("Hot dogs", "each"), ("Burger buns", "each"),
    ("Burger patties", "each"), ("Cheese slices", "each"), ("Corn kernels", "oz"),
    ("Pretzel dough", "each"), ("Tortilla chips", "oz"), ("Cheese sauce", "oz"),
    ("Chicken tenders", "each"), ("Potatoes", "oz"), ("Pizza slices", "each"),
    ("Bratwurst", "each"), ("Beer keg", "oz"), ("Soda syrup", "oz"),
    ("Bottled water", "each"), ("Cups", "each"), ("Candy", "each"),
]

# item name -> {ingredient name: qty consumed to make one}
RECIPES = {
    "Hot Dog": {"Hot dog buns": 1, "Hot dogs": 1},
    "Cheeseburger": {"Burger buns": 1, "Burger patties": 1, "Cheese slices": 1},
    "Popcorn": {"Corn kernels": 3},
    "Soft Pretzel": {"Pretzel dough": 1},
    "Nachos": {"Tortilla chips": 4, "Cheese sauce": 3},
    "Chicken Tenders": {"Chicken tenders": 4},
    "French Fries": {"Potatoes": 8},
    "Pizza Slice": {"Pizza slices": 1},
    "Bratwurst": {"Bratwurst": 1, "Hot dog buns": 1},
    "Draft Beer": {"Beer keg": 16, "Cups": 1},
    "Premium Beer": {"Beer keg": 16, "Cups": 1},
    "Seltzer": {"Beer keg": 12, "Cups": 1},
    "Soft Drink": {"Soda syrup": 2, "Cups": 1},
    "Lemonade": {"Soda syrup": 2, "Cups": 1},
    "Bottled Water": {"Bottled water": 1},
    "Candy": {"Candy": 1},
    "Peanuts": {"Corn kernels": 2},
    "Cookie": {"Pretzel dough": 1},
    "Hot Chocolate": {"Soda syrup": 2, "Cups": 1},
    "Coffee": {"Soda syrup": 1, "Cups": 1},
}

# Which categories each stand kind sells. This is the stand/item correlation that the
# planted "correlated columns" pathology depends on (a beer stand sells beer).
KIND_CATEGORIES = {
    "food":   {"hot food", "drink"},
    "snack":  {"snack", "drink"},
    "beer":   {"beer", "drink", "snack"},
    "mixed":  {"hot food", "snack", "drink", "beer"},
}

# ----------------------------------------------------------------------------------
# Distributions
# ----------------------------------------------------------------------------------


class Zipf:
    """Zipf(s) sampler over ranks 0..n-1 (rank 0 is the most popular).

    weight(rank) = 1 / (rank+1)^s. s = 0 is uniform; larger s is more skewed.
    Sampling is O(log n) with a precomputed cumulative table.
    """

    def __init__(self, n: int, s: float):
        self.n = n
        self.cum = list(itertools.accumulate(1.0 / (k ** s) for k in range(1, n + 1)))
        self.total = self.cum[-1]

    def sample(self, rng: random.Random) -> int:
        return bisect.bisect_left(self.cum, rng.random() * self.total)


# Time of an order, in minutes relative to kickoff. Mirrors workload-design.md section 1:
# about 60% of orders land in the ~30 minutes around halftime.
HALFTIME_MIN = 100


def sample_order_minute(rng: random.Random) -> float:
    r = rng.random()
    if r < 0.60:                       # halftime rush
        return rng.uniform(HALFTIME_MIN - 15, HALFTIME_MIN + 15)
    if r < 0.85:                       # gates open through first half
        return rng.uniform(-45, HALFTIME_MIN - 15)
    return rng.uniform(HALFTIME_MIN + 15, 200)  # second half


# ----------------------------------------------------------------------------------
# Calendar: 6 seasons x 7 home games
# ----------------------------------------------------------------------------------

OPPONENTS = [
    "Appalachian State", "Old Dominion", "Georgia Southern", "Marshall", "Coastal Carolina",
    "Troy", "Louisiana", "South Alabama", "Georgia State", "Arkansas State", "Southern Miss",
    "Texas State", "Liberty", "Richmond", "William & Mary", "Villanova", "Elon",
    "Towson", "Delaware", "Norfolk State", "Morgan State", "Charlotte",
]
SEASONS = [2020, 2021, 2022, 2023, 2024, 2025]
GAMES_PER_SEASON = 7
KICKOFF_UTC_HOUR = 16  # noon Eastern


def season_dates(year: int) -> list[date]:
    """Seven Saturdays starting at the first Saturday on or after Sep 1."""
    d = date(year, 9, 1)
    d += timedelta(days=(5 - d.weekday()) % 7)
    return [d + timedelta(days=7 * i) for i in range(GAMES_PER_SEASON)]


# ----------------------------------------------------------------------------------
# Generation
# ----------------------------------------------------------------------------------

TABLES = [
    "order_status_history", "order_items", "orders", "stand_inventory_finished",
    "stand_inventory_raw", "customers", "recipes", "ingredients", "stand_menu",
    "menu_items", "stands", "games",
]
SEQUENCES = [  # (sequence's table, id column)
    ("games", "game_id"), ("stands", "stand_id"), ("menu_items", "item_id"),
    ("ingredients", "ingredient_id"), ("customers", "customer_id"),
    ("orders", "order_id"), ("order_status_history", "history_id"),
]

# Mean group size is ~2.5 lines per order (workload-design.md section 1).
LINE_COUNT_WEIGHTS = [(1, 0.20), (2, 0.35), (3, 0.25), (4, 0.15), (5, 0.05)]
MOBILE_SHARE = 0.35
CANCEL_SHARE = 0.02
EMPTY = object()


def build_reference(rng: random.Random):
    """Reference tables as plain row lists plus lookups used by the order generator."""
    stands = [(i + 1, n, lvl, k, True) for i, (n, lvl, k) in enumerate(STANDS)]
    items = [(i + 1, n, c, p, a) for i, (n, c, p, a) in enumerate(MENU)]
    item_by_name = {r[1]: r for r in items}
    ingredients = [(i + 1, n, u) for i, (n, u) in enumerate(INGREDIENTS)]
    ing_id = {r[1]: r[0] for r in ingredients}
    recipes = [
        (item_by_name[item][0], ing_id[ing], float(qty))
        for item, parts in RECIPES.items() for ing, qty in parts.items()
    ]
    # stand_menu: every stand sells items whose category fits its kind.
    stand_menu = []
    stand_items: dict[int, list[tuple]] = {}   # stand_id -> items in popularity order
    for sid, _, _, kind, _ in stands:
        sold = [it for it in items if it[2] in KIND_CATEGORIES[kind]]
        stand_items[sid] = sold
        stand_menu += [(sid, it[0]) for it in sold]
    inv_raw = [(sid, iid, float(rng.randint(500, 4000)))
               for sid, *_ in stands for iid, *_ in ingredients]
    inv_fin = [(sid, it[0], rng.randint(0, 150))
               for sid in stand_items for it in stand_items[sid]]
    return stands, items, ingredients, recipes, stand_menu, inv_raw, inv_fin, stand_items


def make_games(rng: random.Random):
    games = []
    gid = 0
    opp = OPPONENTS[:]
    for year in SEASONS:
        for d in season_dates(year):
            gid += 1
            games.append((gid, d, opp[(gid - 1) % len(opp)], rng.randint(20500, 26500)))
    return games


def iter_game_orders(rng, game, n_orders, first_order_id, first_hist_id, stands, stand_zipf,
                     stand_items, item_zipf_cache, cust_zipf, n_customers, s_item):
    """Build the rows for one game. Returns (orders, order_items, history) lists."""
    game_id, game_date = game[0], game[1]
    kickoff = datetime(game_date.year, game_date.month, game_date.day,
                       KICKOFF_UTC_HOUR, 0, tzinfo=timezone.utc)
    counts = [c for c, _ in LINE_COUNT_WEIGHTS]
    cum_line_w = list(itertools.accumulate(w for _, w in LINE_COUNT_WEIGHTS))

    # Sort times so order_id increases with placed_at, like a real serial key would.
    minutes = sorted(sample_order_minute(rng) for _ in range(n_orders))

    orders, lines, hist = [], [], []
    oid, hid = first_order_id, first_hist_id
    for m in minutes:
        placed = kickoff + timedelta(minutes=m)
        sid = stands[stand_zipf.sample(rng)][0]
        sold = stand_items[sid]
        if sid not in item_zipf_cache:
            item_zipf_cache[sid] = Zipf(len(sold), s_item)
        z = item_zipf_cache[sid]

        n_lines = counts[bisect.bisect_left(cum_line_w, rng.random() * cum_line_w[-1])]
        n_lines = min(n_lines, len(sold))
        chosen: list[int] = []
        while len(chosen) < n_lines:               # distinct items within one order
            k = z.sample(rng)
            if k not in chosen:
                chosen.append(k)

        total = 0
        for line_no, k in enumerate(chosen, start=1):
            it = sold[k]
            qty = 1 if rng.random() < 0.7 else rng.randint(2, 4)
            total += qty * it[3]
            lines.append((oid, line_no, it[0], qty, it[3]))

        mobile = rng.random() < MOBILE_SHARE
        channel = "mobile" if mobile else "walkup"
        cust = (cust_zipf.sample(rng) + 1) if mobile else None

        # Status lifecycle with plausible delays (minutes of kitchen time).
        t_prep = placed + timedelta(seconds=rng.uniform(20, 180))
        if rng.random() < CANCEL_SHARE:
            status = "cancelled"
            t_end = t_prep + timedelta(seconds=rng.uniform(10, 120))
            steps = [("placed", placed), ("preparing", t_prep), ("cancelled", t_end)]
        else:
            status = "picked_up"
            t_ready = t_prep + timedelta(seconds=rng.uniform(120, 480))
            t_end = t_ready + timedelta(seconds=rng.uniform(30, 600))
            steps = [("placed", placed), ("preparing", t_prep),
                     ("ready", t_ready), ("picked_up", t_end)]

        orders.append((oid, game_id, sid, cust, channel, status, total, placed, t_end))
        for st, ts in steps:
            hist.append((hid, oid, st, ts))
            hid += 1
        oid += 1
    return orders, lines, hist


async def load(args):
    rng = random.Random(args.seed)
    n_customers = max(1000, int(200_000 * args.scale))
    orders_per_game = max(50, int(25_000 * args.scale))

    conn = await asyncpg.connect(args.dsn)
    t0 = time.time()
    try:
        if args.truncate:
            await conn.execute("TRUNCATE " + ", ".join(TABLES) + " RESTART IDENTITY CASCADE")
        elif await conn.fetchval("SELECT count(*) FROM games"):
            sys.exit("Database already has data. Re-run with --truncate to reload.")

        await conn.execute("SET session_replication_role = replica")

        (stands, items, ingredients, recipes, stand_menu,
         inv_raw, inv_fin, stand_items) = build_reference(rng)
        games = make_games(rng)

        async def copy(table, cols, rows):
            await conn.copy_records_to_table(table, records=rows, columns=cols)

        await copy("games", ["game_id", "game_date", "opponent", "attendance"], games)
        await copy("stands", ["stand_id", "name", "level", "kind", "is_open"], stands)
        await copy("menu_items", ["item_id", "name", "category", "price_cents", "is_alcohol"], items)
        await copy("stand_menu", ["stand_id", "item_id"], stand_menu)
        await copy("ingredients", ["ingredient_id", "name", "unit"], ingredients)
        await copy("recipes", ["item_id", "ingredient_id", "qty"], recipes)
        await copy("stand_inventory_raw", ["stand_id", "ingredient_id", "qty_on_hand"], inv_raw)
        await copy("stand_inventory_finished", ["stand_id", "item_id", "qty_ready"], inv_fin)

        # Customers: created over the six seasons. Email is unique by construction.
        base = datetime(2020, 8, 1, tzinfo=timezone.utc)
        span_s = int(timedelta(days=365 * 6).total_seconds())
        customers = [(i, f"fan{i:07d}@example.com", base + timedelta(seconds=rng.randrange(span_s)))
                     for i in range(1, n_customers + 1)]
        for i in range(0, len(customers), 50_000):
            await copy("customers", ["customer_id", "email", "created_at"], customers[i:i + 50_000])
        del customers

        stand_zipf = Zipf(len(stands), args.s_stand)
        cust_zipf = Zipf(n_customers, args.s_customer)
        item_zipf_cache: dict[int, Zipf] = {}

        oid = hid = 1
        n_orders = n_lines = n_hist = 0
        for g in games:
            # attendance varies, so orders per game vary a little around the target
            n = int(orders_per_game * g[3] / 25_000)
            orders, lines, hist = iter_game_orders(
                rng, g, n, oid, hid, stands, stand_zipf, stand_items, item_zipf_cache,
                cust_zipf, n_customers, args.s_item)
            await copy("orders", ["order_id", "game_id", "stand_id", "customer_id", "channel",
                                   "status", "total_cents", "placed_at", "updated_at"], orders)
            await copy("order_items", ["order_id", "line_no", "item_id", "qty", "unit_price_cents"], lines)
            await copy("order_status_history", ["history_id", "order_id", "status", "changed_at"], hist)
            oid += len(orders)
            hid += len(hist)
            n_orders += len(orders)
            n_lines += len(lines)
            n_hist += len(hist)
            print(f"  game {g[0]:>2}/{len(games)}  {g[1]}  orders so far: {n_orders:,}", flush=True)

        await conn.execute("RESET session_replication_role")

        # Move every serial sequence past the ids we inserted by hand.
        for tbl, col in SEQUENCES:
            await conn.execute(
                f"SELECT setval(pg_get_serial_sequence('{tbl}', '{col}'), "
                f"GREATEST((SELECT max({col}) FROM {tbl}), 1))")

        print(f"loaded in {time.time() - t0:.1f}s; running VACUUM ANALYZE ...")
        await conn.execute("VACUUM ANALYZE")
        await verify(conn)
    finally:
        await conn.close()


async def verify(conn):
    """Checks that the bulk load (which skipped FK checks) left the data consistent."""
    checks = {
        "orders with no game":         "SELECT count(*) FROM orders o LEFT JOIN games g USING (game_id) WHERE g.game_id IS NULL",
        "orders with no stand":        "SELECT count(*) FROM orders o LEFT JOIN stands s USING (stand_id) WHERE s.stand_id IS NULL",
        "mobile orders, bad customer": "SELECT count(*) FROM orders o LEFT JOIN customers c USING (customer_id) WHERE o.channel='mobile' AND c.customer_id IS NULL",
        "lines with no order":         "SELECT count(*) FROM order_items i LEFT JOIN orders o USING (order_id) WHERE o.order_id IS NULL",
        "lines with no item":          "SELECT count(*) FROM order_items i LEFT JOIN menu_items m USING (item_id) WHERE m.item_id IS NULL",
        "history with no order":       "SELECT count(*) FROM order_status_history h LEFT JOIN orders o USING (order_id) WHERE o.order_id IS NULL",
        "order total != sum of lines": "SELECT count(*) FROM orders o JOIN (SELECT order_id, sum(qty*unit_price_cents) t FROM order_items GROUP BY 1) l USING (order_id) WHERE o.total_cents <> l.t",
        "stand sells item it should not": "SELECT count(*) FROM order_items i JOIN orders o USING (order_id) LEFT JOIN stand_menu sm ON sm.stand_id=o.stand_id AND sm.item_id=i.item_id WHERE sm.item_id IS NULL",
        "final status != last history": "SELECT count(*) FROM orders o JOIN (SELECT DISTINCT ON (order_id) order_id, status FROM order_status_history ORDER BY order_id, changed_at DESC, history_id DESC) lh USING (order_id) WHERE lh.status <> o.status",
    }
    bad = 0
    print("\nconsistency checks (all should be 0):")
    for label, sql in checks.items():
        n = await conn.fetchval(sql)
        bad += n
        print(f"  {label:<34} {n}")
    print("\nrow counts:")
    for t in ["games", "stands", "menu_items", "customers", "orders", "order_items", "order_status_history"]:
        print(f"  {t:<22} {await conn.fetchval(f'SELECT count(*) FROM {t}'):>12,}")
    mob = await conn.fetchval("SELECT round(100.0*avg((channel='mobile')::int),1) FROM orders")
    rush = await conn.fetchval(
        "SELECT round(100.0*avg((extract(epoch FROM (placed_at AT TIME ZONE 'UTC') - date_trunc('day', placed_at AT TIME ZONE 'UTC') - interval '16 hours')/60 "
        "BETWEEN 85 AND 115)::int),1) FROM orders")
    print(f"\n  mobile share {mob}%   orders in the 30-min halftime window {rush}%")
    if bad:
        sys.exit(f"\nFAILED: {bad} inconsistent rows")
    print("\nOK")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dsn", default=DEFAULT_DSN)
    p.add_argument("--scale", type=float, default=0.1, help="1.0 = ~1.05M orders; 0.1 for development")
    p.add_argument("--seed", type=int, default=374)
    p.add_argument("--truncate", action="store_true", help="empty all tables first (needed to reload)")
    p.add_argument("--s-item", type=float, default=1.1, help="Zipf exponent for menu item choice")
    p.add_argument("--s-stand", type=float, default=0.8, help="Zipf exponent for stand choice")
    p.add_argument("--s-customer", type=float, default=0.9, help="Zipf exponent for mobile customers")
    asyncio.run(load(p.parse_args()))


if __name__ == "__main__":
    main()
