#!/usr/bin/env python3
"""Create the concessions role, database and schema on a running PostgreSQL server.

    python db/setup.py --admin-password password --host 127.0.0.1 --port 5433

Server settings are NOT touched here: the tier study applies them from tiers/ and attempts/
through scripts/wsl_apply.py. Re-running is safe. Use --reset to drop and recreate the
database (all data is lost).
"""
from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

import asyncpg

ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS = ROOT / "db" / "migrations"


async def main_async(a):
    admin = await asyncpg.connect(host=a.host, port=a.port, user=a.admin_user,
                                  password=a.admin_password, database="postgres")
    try:
        major = int(await admin.fetchval("SHOW server_version_num")) // 10000
        if major < 15:
            sys.exit(f"PostgreSQL {major} is too old; install 15 or newer (16 recommended)")
        if major != 16:
            print(f"note: server is PostgreSQL {major}; the project was designed on 16, which is fine")
        a.major = major

        if not await admin.fetchval("SELECT 1 FROM pg_roles WHERE rolname = 'concessions'"):
            # superuser so the harness can create/drop the per-trial databases
            await admin.execute("CREATE ROLE concessions LOGIN SUPERUSER PASSWORD 'concessions'")
            print("created role concessions")
        else:
            # make sure an existing role matches what every script expects
            await admin.execute("ALTER ROLE concessions LOGIN SUPERUSER PASSWORD 'concessions'")
            print("role concessions exists; password and permissions reset")
        exists = await admin.fetchval("SELECT 1 FROM pg_database WHERE datname = 'concessions'")
        if exists and a.reset:
            await admin.execute('DROP DATABASE concessions WITH (FORCE)')
            exists = False
        if not exists:
            await admin.execute("CREATE DATABASE concessions OWNER concessions")
            print("created database concessions")
            fresh = True
        else:
            fresh = False
    finally:
        await admin.close()

    if fresh:
        db = await asyncpg.connect(host=a.host, port=a.port, user="concessions",
                                   password="concessions", database="concessions")
        try:
            for f in sorted(MIGRATIONS.glob("*.sql")):
                print(f"running {f.name}")
                await db.execute(f.read_text())
        finally:
            await db.close()
    else:
        print("database concessions already exists; migrations skipped (use --reset to rebuild)")

    print("\nnext: load data with datagen/generate.py (see docs/pc-setup.md)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--admin-password", required=True, help="password of the 'postgres' superuser from install")
    p.add_argument("--admin-user", default="postgres")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=5433)
    p.add_argument("--reset", action="store_true", help="drop and recreate the concessions database")
    a = p.parse_args()
    try:
        asyncio.run(main_async(a))
    except (OSError, asyncpg.PostgresError) as e:
        sys.exit(f"setup failed: {e}")


if __name__ == "__main__":
    main()
