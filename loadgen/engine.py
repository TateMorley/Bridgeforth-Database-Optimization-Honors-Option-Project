"""Open-loop load engine (docs/workload-design.md section 5).

How it works, in plain terms:

* A single scheduler decides in advance WHEN each request should be sent. Gaps between
  requests are random (exponential), which is what real independent arrivals look like
  (a Poisson process). The schedule does not care whether earlier requests have finished.
* Each request runs as its own asyncio task and borrows a connection from a fixed-size pool.
  If every connection is busy the request waits in line for one, just like a real app server.
* Every request records four timestamps:
      intended  when the schedule said it should start
      launched  when the task actually started running (client-side lag shows up here)
      started   when it got a database connection
      ended     when the database work finished
  "latency" = ended - intended. This is the number users feel and it includes all queueing.
  "service" = ended - started. This is what a naive closed-loop tester would report.
  The gap between the two is coordinated omission made visible.
"""
from __future__ import annotations

import asyncio
import random
import sys
import time

import asyncpg

from workload import (ERROR, OUTCOME_NAMES, SHED, TIMEOUT, TXN_TYPES, Workload)

REAL_HALFTIME_ORDERS_PER_SEC = 15_000 / (30 * 60)   # ~8.33, see workload-design.md section 1

# Windows wakes sleeping code on a ~15.6 ms timer tick, which showed up as ~15 ms of client
# lag on every request. Fix: ask Windows for a 1 ms tick, and for the last stretch before each
# scheduled send, yield in a tight loop instead of sleeping. Costs about one CPU core on
# Windows; Linux and macOS sleep precisely and skip this.
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.winmm.timeBeginPeriod(1)
    except Exception:  # noqa: BLE001
        pass
    SPIN_S = 0.016
else:
    SPIN_S = 0.0


def total_rate(load: float, mix: dict[str, float]) -> float:
    """Transactions/second for a load multiplier. 1x = real halftime ORDER rate, and the other
    transaction types arrive in proportion to the mix (so 1x is ~55.6 tx/s with the default mix)."""
    share = mix["place_order"] / sum(mix.values())
    return load * REAL_HALFTIME_ORDERS_PER_SEC / share


async def run_load(dsn: str, *, load: float, warmup: float, duration: float, mix: dict[str, float],
                   workload: Workload, seed: int, pool_size: int, max_inflight: int,
                   on_warmup_done=None, drain_timeout: float = 120.0, progress: bool = True):
    """Run warmup + duration seconds of open-loop load. Returns (records, info).

    records: list of (txn_index, intended, launched, started, ended, outcome), times in
    seconds relative to the start of the measurement window (warm-up requests are negative
    and get dropped by the caller)."""
    rng = random.Random(seed)
    rate = total_rate(load, mix)
    names = [t for t in TXN_TYPES if mix.get(t, 0) > 0]
    weights = [mix[t] for t in names]
    txn_index = {t: i for i, t in enumerate(TXN_TYPES)}

    pool = await asyncpg.create_pool(
        dsn, min_size=pool_size, max_size=pool_size,
        server_settings={"application_name": "concessions-loadgen", "statement_timeout": "120s"})
    async with pool.acquire() as c:
        await workload.init(c, random.Random(seed + 1))

    records: list[tuple] = []
    errors: dict[str, int] = {}
    inflight = 0
    tasks: set[asyncio.Task] = set()
    clock = time.perf_counter
    t0 = clock() + 0.25                       # schedule origin
    t_measure = t0 + warmup                   # times are reported relative to this

    async def one(txn: str, intended: float):
        nonlocal inflight
        launched = clock()
        started = launched
        outcome = ERROR
        try:
            async with pool.acquire() as conn:
                started = clock()
                outcome = await workload.run(txn, conn)
        except asyncio.CancelledError:
            outcome = TIMEOUT
        except Exception as e:  # noqa: BLE001 - every failure is data
            key = type(e).__name__
            errors[key] = errors.get(key, 0) + 1
            outcome = ERROR
        finally:
            inflight -= 1
            records.append((txn_index[txn], intended - t_measure, launched - t_measure,
                            started - t_measure, clock() - t_measure, outcome))

    warm_fired = False
    next_t = t0
    end_t = t0 + warmup + duration
    last_report = t0
    sent = 0
    while True:
        next_t += rng.expovariate(rate)
        if next_t >= end_t:
            break
        if not warm_fired and next_t >= t_measure:
            warm_fired = True
            if on_warmup_done:
                await on_warmup_done()
        delay = next_t - clock()
        if delay > SPIN_S + 0.0005:
            await asyncio.sleep(delay - SPIN_S)
        if SPIN_S:
            while clock() < next_t:           # high-resolution wait (Windows only)
                await asyncio.sleep(0)
        elif delay <= 0.0005 and sent % 64 == 0:
            await asyncio.sleep(0)            # behind schedule: still let tasks run
        txn = rng.choices(names, weights)[0]
        sent += 1
        if inflight >= max_inflight:          # overload protection: count it, do not send
            records.append((txn_index[txn], next_t - t_measure, next_t - t_measure,
                            next_t - t_measure, next_t - t_measure, SHED))
            continue
        inflight += 1
        task = asyncio.create_task(one(txn, next_t))
        tasks.add(task)
        task.add_done_callback(tasks.discard)
        if progress and clock() - last_report >= 10:
            last_report = clock()
            phase = "warm-up" if clock() < t_measure else "measure"
            print(f"    t={clock() - t0:6.0f}s  {phase:<7}  sent={sent:>9,}  in-flight={inflight:>5}",
                  flush=True)

    if not warm_fired and on_warmup_done:
        await on_warmup_done()
    # Let in-flight requests finish; anything still running after drain_timeout is a timeout.
    if tasks:
        done, pending = await asyncio.wait(set(tasks), timeout=drain_timeout)
        for t in pending:
            t.cancel()
        if pending:
            await asyncio.wait(pending, timeout=5)
    await pool.close()

    info = {
        "target_rate_tps": rate,
        "scheduled": sent,
        "errors_by_type": errors,
        "outcome_names": OUTCOME_NAMES,
        "txn_names": TXN_TYPES,
    }
    return records, info
