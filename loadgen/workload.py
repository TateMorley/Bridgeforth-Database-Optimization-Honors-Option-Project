"""The simulated application: the seven transactions from docs/workload-design.md section 3.

Everything the "app" sends to the database is in this file, so when an experiment changes a
query you change it here and the diff shows exactly what moved.

Planted pathologies (docs/workload-design.md section 8) are switched on with --plant. With no
--plant flags the queries are written the straightforward way. Each plant swaps one query for
a realistic bad version so you can observe the symptom, diagnose it, and fix it:

    n_plus_one          check_order_status fetches the order, then each line in a loop
    type_mismatch       check_order_status compares orders.order_id (bigint) to a numeric
    function_on_column  sales_report filters on date(placed_at) instead of game_id
"""
from __future__ import annotations

import bisect
import itertools
import random
from collections import deque
from decimal import Decimal

PLANTS = {"n_plus_one", "type_mismatch", "function_on_column"}

TXN_TYPES = [
    "browse_menu", "check_order_status", "place_order", "advance_order_status",
    "stand_queue", "restock", "sales_report", "season_report",
]
# Report weights halved on Dec 9 (stand_queue 3.0 -> 1.5, sales_report 0.5 -> 0.25,
# season_report 0.2 -> 0.1) so Tier 1 (0.5 CPU, 384 MB) survives 1x. The order rate does not
# change: engine.total_rate() sets the total rate from place_order's share, so orders still
# arrive at the real halftime rate. See docs/workload-design.md, 'Changed Dec 9'.
DEFAULT_MIX = {
    "browse_menu": 40.0,
    "check_order_status": 30.0,
    "place_order": 15.0,
    "advance_order_status": 10.0,
    "stand_queue": 1.5,
    "restock": 1.5,
    "sales_report": 0.25,
    "season_report": 0.1,
}

# Outcomes recorded per request
OK, OUT_OF_STOCK, NOOP, ERROR, SHED, TIMEOUT = range(6)
OUTCOME_NAMES = ["ok", "out_of_stock", "noop", "error", "shed", "timeout"]

LIVE_GAME_OPPONENT = "Live benchmark game"
LINE_COUNT_WEIGHTS = [(1, 0.20), (2, 0.35), (3, 0.25), (4, 0.15), (5, 0.05)]  # same as datagen
MOBILE_SHARE = 0.35
CANCEL_SHARE = 0.02
RESTOCK_BATCH = 40
NEXT_STATUS = {"placed": "preparing", "preparing": "ready", "ready": "picked_up"}

# ------------------------------------------------------------------------------------------
# SQL. Named so the plan-capture script (explain.py) and pg_stat_statements output line up.
# ------------------------------------------------------------------------------------------

SQL = {
    "browse_menu": """
        SELECT m.item_id, m.name, m.price_cents, COALESCE(f.qty_ready, 0) AS qty_ready
        FROM stand_menu sm
        JOIN menu_items m USING (item_id)
        LEFT JOIN stand_inventory_finished f
               ON f.stand_id = sm.stand_id AND f.item_id = sm.item_id
        WHERE sm.stand_id = $1
        ORDER BY m.item_id""",

    "check_order_status": """
        SELECT o.status, o.updated_at, o.total_cents, oi.line_no, m.name, oi.qty
        FROM orders o
        JOIN order_items oi USING (order_id)
        JOIN menu_items m USING (item_id)
        WHERE o.order_id = $1""",

    # planted: bigint column compared to a numeric parameter -> the PK index is skipped
    "check_order_status_type_mismatch": """
        SELECT o.status, o.updated_at, o.total_cents, oi.line_no, m.name, oi.qty
        FROM orders o
        JOIN order_items oi USING (order_id)
        JOIN menu_items m USING (item_id)
        WHERE o.order_id = $1::numeric""",

    # planted: N+1 (one query for the order, one for the line numbers, one per line)
    "n1_order": "SELECT status, updated_at, total_cents FROM orders WHERE order_id = $1",
    "n1_lines": "SELECT line_no FROM order_items WHERE order_id = $1 ORDER BY line_no",
    "n1_line": """
        SELECT m.name, oi.qty FROM order_items oi JOIN menu_items m USING (item_id)
        WHERE oi.order_id = $1 AND oi.line_no = $2""",

    "place_decrement": """
        UPDATE stand_inventory_finished SET qty_ready = qty_ready - $3
        WHERE stand_id = $1 AND item_id = $2 AND qty_ready >= $3""",
    "place_insert_order": """
        INSERT INTO orders (game_id, stand_id, customer_id, channel, total_cents)
        VALUES ($1, $2, $3, $4, $5) RETURNING order_id""",
    "place_insert_lines": """
        INSERT INTO order_items (order_id, line_no, item_id, qty, unit_price_cents)
        SELECT $1, t.line_no, t.item_id, t.qty, t.price
        FROM unnest($2::smallint[], $3::int[], $4::smallint[], $5::int[])
             AS t(line_no, item_id, qty, price)""",

    "advance": """
        UPDATE orders SET status = $2
        WHERE order_id = $1 AND status = $3""",

    "stand_queue": """
        SELECT order_id, status, channel, placed_at
        FROM orders
        WHERE stand_id = $1 AND status IN ('placed', 'preparing', 'ready')
        ORDER BY placed_at
        LIMIT 50""",

    # lock raw rows in a fixed order (ingredient_id) so concurrent restocks cannot deadlock
    "restock_lock_raw": """
        SELECT r.ingredient_id, r.qty_on_hand, rc.qty
        FROM recipes rc
        JOIN stand_inventory_raw r
          ON r.stand_id = $1 AND r.ingredient_id = rc.ingredient_id
        WHERE rc.item_id = $2
        ORDER BY r.ingredient_id
        FOR UPDATE OF r""",
    "restock_consume_raw": """
        UPDATE stand_inventory_raw r SET qty_on_hand = r.qty_on_hand - rc.qty * $3
        FROM recipes rc
        WHERE rc.item_id = $2 AND r.stand_id = $1 AND r.ingredient_id = rc.ingredient_id""",
    "restock_add_finished": """
        UPDATE stand_inventory_finished SET qty_ready = qty_ready + $3
        WHERE stand_id = $1 AND item_id = $2""",

    "sales_report": """
        SELECT m.name, sum(oi.qty) AS units, sum(oi.qty * oi.unit_price_cents) AS revenue_cents
        FROM orders o
        JOIN order_items oi USING (order_id)
        JOIN menu_items m USING (item_id)
        WHERE o.game_id = $1 AND o.status <> 'cancelled'
        GROUP BY m.name
        ORDER BY revenue_cents DESC""",

    # memory-hungry on purpose: groups and sorts every mobile order in history, so it spills
    # to temp files when work_mem is small
    "season_report": """
        SELECT o.customer_id, count(DISTINCT o.order_id) AS orders,
               sum(oi.qty * oi.unit_price_cents) AS spent_cents
        FROM orders o
        JOIN order_items oi USING (order_id)
        WHERE o.customer_id IS NOT NULL AND o.status <> 'cancelled'
        GROUP BY o.customer_id
        ORDER BY spent_cents DESC
        LIMIT 100""",

    # planted: function wrapped around the column; an index on placed_at cannot be used
    "sales_report_function_on_column": """
        SELECT m.name, sum(oi.qty) AS units, sum(oi.qty * oi.unit_price_cents) AS revenue_cents
        FROM orders o
        JOIN order_items oi USING (order_id)
        JOIN menu_items m USING (item_id)
        WHERE date(o.placed_at AT TIME ZONE 'UTC') = $1 AND o.status <> 'cancelled'
        GROUP BY m.name
        ORDER BY revenue_cents DESC""",
}


class OutOfStock(Exception):
    pass


class Zipf:
    """Zipf(s) over ranks 0..n-1; rank 0 most popular. Same definition as datagen."""

    def __init__(self, n: int, s: float):
        self.n = n
        self.cum = list(itertools.accumulate(1.0 / (k ** s) for k in range(1, n + 1)))
        self.total = self.cum[-1]

    def sample(self, rng: random.Random) -> int:
        return bisect.bisect_left(self.cum, rng.random() * self.total)


class Workload:
    """Holds the client-side state the app would have (open orders per stand, recently placed
    mobile orders) and runs one transaction at a time on a given connection."""

    def __init__(self, s_item: float, s_stand: float, s_customer: float, plants: set[str]):
        bad = plants - PLANTS
        if bad:
            raise ValueError(f"unknown --plant {sorted(bad)}; choose from {sorted(PLANTS)}")
        self.s_item, self.s_stand, self.s_customer = s_item, s_stand, s_customer
        self.plants = plants

    async def init(self, conn, rng: random.Random):
        """Read reference data and the live game's open orders. Not timed."""
        self.live_game = await conn.fetchval(
            "SELECT game_id FROM games WHERE opponent = $1", LIVE_GAME_OPPONENT)
        if self.live_game is None:
            raise SystemExit("No live game found. Run: python loadgen/prepare.py")
        # stand_id order == popularity rank (datagen assigns Zipf ranks in id order)
        self.stands = [r["stand_id"] for r in
                       await conn.fetch("SELECT stand_id FROM stands ORDER BY stand_id")]
        self.stand_zipf = Zipf(len(self.stands), self.s_stand)
        prices = {r["item_id"]: r["price_cents"] for r in
                  await conn.fetch("SELECT item_id, price_cents FROM menu_items")}
        self.stand_items: dict[int, list[tuple[int, int]]] = {s: [] for s in self.stands}
        for r in await conn.fetch("SELECT stand_id, item_id FROM stand_menu ORDER BY stand_id, item_id"):
            self.stand_items[r["stand_id"]].append((r["item_id"], prices[r["item_id"]]))
        self.item_zipf = {s: Zipf(len(v), self.s_item) for s, v in self.stand_items.items()}
        self.n_customers = await conn.fetchval("SELECT max(customer_id) FROM customers")
        self.cust_zipf = Zipf(min(self.n_customers, 200_000), self.s_customer)
        self.game_ids = [r["game_id"] for r in await conn.fetch(
            "SELECT game_id FROM games WHERE game_id <> $1 ORDER BY game_id", self.live_game)]
        self.game_dates = {r["game_id"]: r["game_date"] for r in
                           await conn.fetch("SELECT game_id, game_date FROM games")}

        # Kitchen queues: oldest first. An order is popped while a task works on it, so two
        # tasks never advance the same order at once.
        self.open_orders: dict[int, deque] = {s: deque() for s in self.stands}
        self.recent_mobile: deque[int] = deque(maxlen=5000)
        for r in await conn.fetch(
                "SELECT order_id, stand_id, status::text AS status, channel::text AS channel "
                "FROM orders WHERE game_id = $1 AND status IN ('placed','preparing','ready') "
                "ORDER BY placed_at", self.live_game):
            self.open_orders[r["stand_id"]].append([r["order_id"], r["status"]])
            if r["channel"] == "mobile":
                self.recent_mobile.append(r["order_id"])
        self.rng = rng

    # --------------------------------------------------------------------------------------

    def pick_stand(self) -> int:
        return self.stands[self.stand_zipf.sample(self.rng)]

    async def run(self, txn: str, conn) -> int:
        return await getattr(self, txn)(conn)

    async def browse_menu(self, conn) -> int:
        await conn.fetch(SQL["browse_menu"], self.pick_stand())
        return OK

    async def check_order_status(self, conn) -> int:
        if not self.recent_mobile:
            return NOOP
        # recency-weighted: most polls are for orders placed in the last few minutes
        back = min(int(self.rng.expovariate(1 / 200)), len(self.recent_mobile) - 1)
        order_id = self.recent_mobile[-1 - back]
        if "type_mismatch" in self.plants:
            await conn.fetch(SQL["check_order_status_type_mismatch"], Decimal(order_id))
        elif "n_plus_one" in self.plants:
            await conn.fetchrow(SQL["n1_order"], order_id)
            for r in await conn.fetch(SQL["n1_lines"], order_id):
                await conn.fetchrow(SQL["n1_line"], order_id, r["line_no"])
        else:
            await conn.fetch(SQL["check_order_status"], order_id)
        return OK

    async def place_order(self, conn) -> int:
        rng = self.rng
        stand = self.pick_stand()
        sold, z = self.stand_items[stand], self.item_zipf[stand]
        counts = [c for c, _ in LINE_COUNT_WEIGHTS]
        n_lines = min(rng.choices(counts, weights=[w for _, w in LINE_COUNT_WEIGHTS])[0], len(sold))
        chosen: list[int] = []
        while len(chosen) < n_lines:
            k = z.sample(rng)
            if k not in chosen:
                chosen.append(k)
        lines = [(sold[k][0], 1 if rng.random() < 0.7 else rng.randint(2, 4), sold[k][1])
                 for k in chosen]
        lines.sort()  # decrement inventory in item_id order: no lock-order deadlocks
        total = sum(q * p for _, q, p in lines)
        mobile = rng.random() < MOBILE_SHARE
        customer = (self.cust_zipf.sample(rng) + 1) if mobile else None
        try:
            async with conn.transaction():
                for item_id, qty, _ in lines:
                    if await conn.execute(SQL["place_decrement"], stand, item_id, qty) == "UPDATE 0":
                        raise OutOfStock
                order_id = await conn.fetchval(
                    SQL["place_insert_order"], self.live_game, stand, customer,
                    "mobile" if mobile else "walkup", total)
                await conn.execute(
                    SQL["place_insert_lines"], order_id,
                    list(range(1, len(lines) + 1)), [l[0] for l in lines],
                    [l[1] for l in lines], [l[2] for l in lines])
        except OutOfStock:
            return OUT_OF_STOCK
        self.open_orders[stand].append([order_id, "placed"])
        if mobile:
            self.recent_mobile.append(order_id)
        return OK

    async def advance_order_status(self, conn) -> int:
        stand = self.pick_stand()
        q = self.open_orders[stand]
        if not q:  # this stand's kitchen is idle; take the next stand that has work
            q = next((d for d in self.open_orders.values() if d), None)
            if q is None:
                return NOOP
        entry = q.popleft()
        order_id, status = entry
        new = "cancelled" if (status != "ready" and self.rng.random() < CANCEL_SHARE) else NEXT_STATUS[status]
        try:
            await conn.execute(SQL["advance"], order_id, new, status)
        except BaseException:
            q.appendleft(entry)
            raise
        if new not in ("picked_up", "cancelled"):
            entry[1] = new
            q.appendleft(entry)  # still the oldest order at this stand
        return OK

    async def stand_queue(self, conn) -> int:
        await conn.fetch(SQL["stand_queue"], self.pick_stand())
        return OK

    async def season_report(self, conn) -> int:
        await conn.fetch(SQL["season_report"])
        return OK

    async def restock(self, conn) -> int:
        stand = self.pick_stand()
        item_id = self.stand_items[stand][self.item_zipf[stand].sample(self.rng)][0]
        try:
            async with conn.transaction():
                rows = await conn.fetch(SQL["restock_lock_raw"], stand, item_id)
                if any(r["qty_on_hand"] < r["qty"] * RESTOCK_BATCH for r in rows):
                    raise OutOfStock
                await conn.execute(SQL["restock_consume_raw"], stand, item_id, RESTOCK_BATCH)
                await conn.execute(SQL["restock_add_finished"], stand, item_id, RESTOCK_BATCH)
        except OutOfStock:
            return OUT_OF_STOCK
        return OK

    async def sales_report(self, conn) -> int:
        game = self.rng.choice(self.game_ids)  # historical game: cold-ish data
        if "function_on_column" in self.plants:
            await conn.fetch(SQL["sales_report_function_on_column"], self.game_dates[game])
        else:
            await conn.fetch(SQL["sales_report"], game)
        return OK
