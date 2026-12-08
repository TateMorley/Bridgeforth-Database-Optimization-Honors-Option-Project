-- Concessions ordering schema (JMU Bridgeforth Stadium).
-- 12 tables. Business rules live here as constraints/triggers, not in the load generator.
--
-- DELIBERATE BASELINE CHOICE: only primary keys and UNIQUE constraints are indexed.
-- Foreign-key columns are NOT indexed (Postgres does not do this automatically).
-- Index selection is the first tuning experiment, so the baseline stays lean on purpose.

CREATE TYPE order_status  AS ENUM ('placed', 'preparing', 'ready', 'picked_up', 'cancelled');
CREATE TYPE order_channel AS ENUM ('walkup', 'mobile');
CREATE TYPE stand_kind    AS ENUM ('snack', 'beer', 'food', 'mixed');

-- ---------- reference data ----------

CREATE TABLE games (
    game_id     serial PRIMARY KEY,
    game_date   date    NOT NULL UNIQUE,
    opponent    text    NOT NULL,
    attendance  integer NOT NULL CHECK (attendance > 0)
);

CREATE TABLE stands (
    stand_id  serial PRIMARY KEY,
    name      text       NOT NULL UNIQUE,
    level     smallint   NOT NULL CHECK (level IN (1, 2)),
    kind      stand_kind NOT NULL,
    is_open   boolean    NOT NULL DEFAULT true
);

CREATE TABLE menu_items (
    item_id     serial PRIMARY KEY,
    name        text    NOT NULL UNIQUE,
    category    text    NOT NULL,                 -- 'hot food', 'snack', 'drink', 'beer'
    price_cents integer NOT NULL CHECK (price_cents > 0),
    is_alcohol  boolean NOT NULL DEFAULT false
);

CREATE TABLE stand_menu (                         -- which stand sells which item
    stand_id integer NOT NULL REFERENCES stands(stand_id),
    item_id  integer NOT NULL REFERENCES menu_items(item_id),
    PRIMARY KEY (stand_id, item_id)
);

CREATE TABLE ingredients (
    ingredient_id serial PRIMARY KEY,
    name          text NOT NULL UNIQUE,
    unit          text NOT NULL                   -- 'each', 'oz', 'lb'
);

CREATE TABLE recipes (                            -- raw goods consumed to make one finished item
    item_id       integer NOT NULL REFERENCES menu_items(item_id),
    ingredient_id integer NOT NULL REFERENCES ingredients(ingredient_id),
    qty           numeric(8,2) NOT NULL CHECK (qty > 0),
    PRIMARY KEY (item_id, ingredient_id)
);

CREATE TABLE customers (                          -- mobile-app users only; walk-ups are anonymous
    customer_id bigserial PRIMARY KEY,
    email       text        NOT NULL UNIQUE,
    created_at  timestamptz NOT NULL DEFAULT now()
);

-- ---------- inventory: raw goods vs finished goods, per stand ----------

CREATE TABLE stand_inventory_raw (
    stand_id      integer NOT NULL REFERENCES stands(stand_id),
    ingredient_id integer NOT NULL REFERENCES ingredients(ingredient_id),
    qty_on_hand   numeric(10,2) NOT NULL CHECK (qty_on_hand >= 0),   -- can never go negative
    PRIMARY KEY (stand_id, ingredient_id)
);

CREATE TABLE stand_inventory_finished (           -- items prepared and ready to hand over
    stand_id  integer NOT NULL REFERENCES stands(stand_id),
    item_id   integer NOT NULL REFERENCES menu_items(item_id),
    qty_ready integer NOT NULL CHECK (qty_ready >= 0),               -- out-of-stock = 0, never < 0
    PRIMARY KEY (stand_id, item_id)
);

-- ---------- orders ----------

CREATE TABLE orders (
    order_id     bigserial PRIMARY KEY,
    game_id      integer       NOT NULL REFERENCES games(game_id),
    stand_id     integer       NOT NULL REFERENCES stands(stand_id),
    customer_id  bigint        REFERENCES customers(customer_id),
    channel      order_channel NOT NULL,
    status       order_status  NOT NULL DEFAULT 'placed',
    total_cents  integer       NOT NULL CHECK (total_cents >= 0),
    placed_at    timestamptz   NOT NULL DEFAULT now(),
    updated_at   timestamptz   NOT NULL DEFAULT now(),
    -- a mobile order must belong to a customer; a walk-up must not
    CONSTRAINT mobile_has_customer CHECK (
        (channel = 'mobile' AND customer_id IS NOT NULL) OR
        (channel = 'walkup' AND customer_id IS NULL)
    )
);

CREATE TABLE order_items (
    order_id         bigint   NOT NULL REFERENCES orders(order_id),
    line_no          smallint NOT NULL,
    item_id          integer  NOT NULL REFERENCES menu_items(item_id),
    qty              smallint NOT NULL CHECK (qty BETWEEN 1 AND 20),
    unit_price_cents integer  NOT NULL CHECK (unit_price_cents > 0),
    PRIMARY KEY (order_id, line_no)
);

CREATE TABLE order_status_history (
    history_id bigserial PRIMARY KEY,
    order_id   bigint       NOT NULL REFERENCES orders(order_id),
    status     order_status NOT NULL,
    changed_at timestamptz  NOT NULL DEFAULT now()
);
