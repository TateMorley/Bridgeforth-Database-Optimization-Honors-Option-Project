#!/usr/bin/env python3
"""One-time setup of a local PostgreSQL 16 server for this project (replaces Docker).

    python db/setup.py --admin-password <the password you chose when installing Postgres>

What it does:
  1. applies every setting in postgres/postgresql.conf with ALTER SYSTEM, so the committed file
     is the single source of truth for the server's configuration
  2. creates the role "concessions" (password "concessions") and the database "concessions"
  3. runs db/migrations/*.sql in filename order

Then restart the PostgreSQL service once, because shared_buffers and
shared_preload_libraries (pg_stat_statements) only take effect after a restart:

    Windows:  Services app -> "postgresql-x64-16" -> Restart
              (or, in an Administrator PowerShell:  Restart-Service postgresql-x64-16)

Re-running is safe. Use --reset to drop and recreate the database (all data is lost).
"""
from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

import asyncpg

ROOT = Path(__file__).resolve().parent.parent
CONF = ROOT / "postgres" / "postgresql.conf"
MIGRATIONS = ROOT / "db" / "migrations"
SKIP = {"listen_addresses"}  # leave network exposure to the installer's default (localhost)


def read_conf() -> list[tuple[str, str]]:
    out = []
    for line in CONF.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        m = re.match(r"^([a-z_.]+)\s*=\s*(.+)$", line)
        if m and m.group(1) not in SKIP:
            out.append((m.group(1), m.group(2).strip().strip("'")))
    return out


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

        if not a.skip_config:
            print("applying postgres/postgresql.conf:")
        for name, value in ([] if a.skip_config else read_conf()):
            await admin.execute(f"ALTER SYSTEM SET {name} = '{value}'")
            print(f"  {name} = {value}")
        await admin.execute("SELECT pg_reload_conf()")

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
        pending = await admin.fetch(
            "SELECT name, setting, pending_restart FROM pg_settings WHERE pending_restart")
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

    if pending:
        print("\nRESTART POSTGRES NOW so these take effect: "
              + ", ".join(r["name"] for r in pending))
        print(f"  Windows (Administrator PowerShell): Restart-Service postgresql-x64-{a.major}")
        print("  or: Services app -> postgresql-x64-%d -> Restart" % a.major)
    print("\nnext: python datagen/generate.py --scale 1.0 --truncate")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--admin-password", required=True, help="password of the 'postgres' superuser from install")
    p.add_argument("--admin-user", default="postgres")
    p.add_argument("--host", default="localhost")
    p.add_argument("--port", type=int, default=5432)
    p.add_argument("--skip-config", action="store_true",
                   help="create role, database and schema only (tier study: settings come from tiers/)")
    p.add_argument("--reset", action="store_true", help="drop and recreate the concessions database")
    a = p.parse_args()
    try:
        asyncio.run(main_async(a))
    except (OSError, asyncpg.PostgresError) as e:
        sys.exit(f"setup failed: {e}")


if __name__ == "__main__":
    main()
