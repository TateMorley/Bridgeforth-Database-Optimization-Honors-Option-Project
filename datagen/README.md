# datagen

Loads six seasons (42 home games) of synthetic concessions history.

```bash
pip install -r datagen/requirements.txt
python datagen/generate.py --scale 0.1 --truncate     # ~100k orders, a few seconds
python datagen/generate.py --scale 1.0 --truncate     # ~1.0M orders, ~40 s
```

Defaults point at the local database (`localhost:5432`, set up by `db/setup.py`). Use `--dsn` to change.

| Flag | Default | Meaning |
|---|---|---|
| `--scale` | 0.1 | 1.0 is full size (200k customers, ~1.0M orders, ~2.5M lines, ~4.0M status rows) |
| `--seed` | 374 | same seed and scale give byte-identical data |
| `--s-item` / `--s-stand` / `--s-customer` | 1.1 / 0.8 / 0.9 | Zipf exponents from docs/workload-design.md section 4 |
| `--truncate` | off | empty the tables first (required to reload) |

What the data looks like on purpose:

* **Halftime rush:** 60% of each game's orders fall in the 30 minutes around halftime.
* **Skew:** a few items (water, hot dogs, soft drinks) and a few stands take most orders.
* **Stand and item correlation:** a beer stand sells beer. Stands only sell items that fit
  their kind, which sets up the planted "correlated columns" pathology.
* **Lifecycle:** every order has placed, preparing, ready, picked_up rows in
  `order_status_history`; about 2% are cancelled instead.

The load bypasses the status triggers and FK checks for speed (`session_replication_role =
replica`), so the script finishes by running nine consistency queries. All must be zero.
