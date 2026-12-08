-- Order lifecycle enforced in the database:
--   placed -> preparing -> ready -> picked_up      (cancel allowed from placed/preparing)
-- Every status change is also recorded in order_status_history.
--
-- NOTE for the data generator: bulk loads should run with
--   SET session_replication_role = replica;
-- so these triggers do not fire per row; the generator writes history rows itself.

CREATE FUNCTION enforce_order_status_transition() RETURNS trigger AS $$
BEGIN
    IF NEW.status = OLD.status THEN
        RETURN NEW;
    END IF;

    IF NOT (
        (OLD.status = 'placed'    AND NEW.status IN ('preparing', 'cancelled')) OR
        (OLD.status = 'preparing' AND NEW.status IN ('ready', 'cancelled'))     OR
        (OLD.status = 'ready'     AND NEW.status = 'picked_up')
    ) THEN
        RAISE EXCEPTION 'illegal order status transition % -> % (order %)',
            OLD.status, NEW.status, OLD.order_id;
    END IF;

    NEW.updated_at := now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER orders_status_transition
    BEFORE UPDATE OF status ON orders
    FOR EACH ROW EXECUTE FUNCTION enforce_order_status_transition();

CREATE FUNCTION record_order_status() RETURNS trigger AS $$
BEGIN
    INSERT INTO order_status_history (order_id, status, changed_at)
    VALUES (NEW.order_id, NEW.status, now());
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER orders_status_history_ins
    AFTER INSERT ON orders
    FOR EACH ROW EXECUTE FUNCTION record_order_status();

CREATE TRIGGER orders_status_history_upd
    AFTER UPDATE OF status ON orders
    FOR EACH ROW WHEN (OLD.status IS DISTINCT FROM NEW.status)
    EXECUTE FUNCTION record_order_status();
