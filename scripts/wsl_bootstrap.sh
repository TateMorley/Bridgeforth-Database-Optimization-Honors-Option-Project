#!/usr/bin/env bash
# One-time setup INSIDE Ubuntu (WSL2):  sudo bash scripts/wsl_bootstrap.sh
#
# Under the hood: installs PostgreSQL 16 from Ubuntu's packages, which creates a cluster
# configured in /etc/postgresql/16/main. It moves that cluster to port 5433 so it cannot
# collide with the Windows install on 5432, and gives the "postgres" role a local test
# password so the Windows side can connect over 127.0.0.1.
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "run with sudo"; exit 1; }
[ "$(ps -p 1 -o comm=)" = systemd ] || {
  echo "systemd is off. Add these two lines to /etc/wsl.conf:"; echo "[boot]"; echo "systemd=true"
  echo "then run 'wsl --shutdown' in PowerShell and try again."; exit 1; }
apt-get update
apt-get install -y postgresql-16 python3
pg_conftool 16 main set port 5433
systemctl restart postgresql@16-main
runuser -u postgres -- psql -p 5433 -c "ALTER ROLE postgres PASSWORD 'password'"
echo "done: PostgreSQL 16 is listening on port 5433"
