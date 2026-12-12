# PC setup and run guide (Windows)

Personal run guide. This file is listed in `.gitignore`, so it stays on this PC.

Postgres runs inside Ubuntu (WSL2) so each tier's CPU and memory can be capped. The load
generator runs on Windows, outside those caps. You will use two windows:

- **PowerShell**: the Windows side. Start it from the repo folder.
- **Ubuntu**: the Linux side. Start it with `wsl -d Ubuntu-24.04`, then `cd` to the repo.

The repo folder is:

| Where | Path |
|---|---|
| PowerShell | `C:\Users\Tatem\Documents\honors_option\Bridgeforth-Database-Optimization-Honors-Option-Project` |
| Ubuntu | `/mnt/c/Users/Tatem/Documents/honors_option/Bridgeforth-Database-Optimization-Honors-Option-Project` |

## Before you start

In PowerShell, check these print a version:
```powershell
python --version      # 3.11 or newer
git --version
wsl --version         # if this fails, step 1 installs WSL
```
Close other programs and plug the PC in while benchmarks run.

## Part A: WSL (once)

**1. Install Ubuntu.** PowerShell as Administrator:
```powershell
wsl --install -d Ubuntu-24.04
```
Reboot if asked. If it says `ERROR_ALREADY_EXISTS`, Ubuntu is already installed: skip ahead.
On the first launch Ubuntu asks you to create a Linux username and password.
Pick anything and remember it, because `sudo` will ask for it.

**2. Cap what WSL can use.** The file goes in your user profile folder, **not** in the repo.
Plain PowerShell (no Administrator needed):
```powershell
@"
[wsl2]
memory=12GB
processors=8
swap=0
"@ | Set-Content -Path "$env:UserProfile\.wslconfig" -Encoding ascii
wsl --shutdown
```
`wsl --shutdown` makes WSL restart with these limits next time. The 12 GB leaves room above
Tier 4's 8 GB cap, so each tier's own cap is what limits Postgres.

## Part B: Postgres in Ubuntu (once)

Open Ubuntu (`wsl -d Ubuntu-24.04`), then:
```bash
cd "/mnt/c/Users/Tatem/Documents/honors_option/Bridgeforth-Database-Optimization-Honors-Option-Project"
sudo bash scripts/wsl_bootstrap.sh
```
It must end with `PostgreSQL 16 is listening on port 5433`. If it says systemd is off, do
what it prints (add `[boot]` and `systemd=true` to `/etc/wsl.conf`), run `wsl --shutdown` in
PowerShell, and try again.

Now switch the server to Tier 4, so it loads data quickly and `pg_stat_statements` is on:
```bash
sudo python3 scripts/wsl_apply.py --tier 4 --attempt attempts/tier4/00-default.conf
```
It must end with `tier 4 ready: ... knobs verified`. Leave this Ubuntu window open until
Part C is done, so WSL doesn't shut down.

## Part C: create and load the database (once)

PowerShell, from the repo folder:
```powershell
python -m pip install -r loadgen/requirements.txt
python db/setup.py --admin-password password
```
It should print `created database concessions` and run three migrations. Then load the data
(about a minute or two):
```powershell
$db = "postgresql://concessions:concessions@127.0.0.1:5433/concessions"
python datagen/generate.py --dsn $db --scale 2.0 --truncate
python loadgen/prepare.py --dsn $db
```
- The generator must finish with every check at `0` and `OK`.
- `prepare.py` must end with `snapshot saved`.

You only redo this if the data generator changes. `prepare.py` is safe to rerun: it removes the
previous live game before adding a new one and re-saves the snapshot. You can close the Ubuntu window now.

## Part D: smoke tests (about 6 to 20 minutes)

All four tiers at once (about 15 to 20 minutes), in PowerShell. It checks the setup first and
grades each tier on errors, throughput, client lag and warnings:
```powershell
python scripts\smoke_all.py
```
Or run single tiers by hand. Each `run_tier.py` call applies the tier through WSL for you, then
benchmarks.
```powershell
python run_tier.py --tier 4 --attempt 00-default --trials 1 --warmup 10 --duration 60
python run_tier.py --tier 1 --attempt 00-default --trials 1 --warmup 30 --duration 120
```
Open `results\tiers\tier4-00-default\summary.md` and `tier1-00-default` and check:

| Look for | Good |
|---|---|
| `error rate` and the errors column | 0 |
| Throughput | within about 5% of the target (about 54.6 tx/s at 1x) |
| `client lag p99` | under about 5 ms |
| Warnings at the bottom | none |

Watch the `in-flight=` column while a run goes. It should stay in the single or low double
digits. If it keeps climbing, press Ctrl+C right away: the tier cannot keep up, and letting
requests pile up can get Postgres killed by the memory limit.

On Dec 9, Tier 1 could not keep up with the original mix at 1x (it was killed by the memory
limit), so the three report weights were halved; see `docs/workload-design.md`, "Changed Dec 9".
Before the real runs, validate Tier 1 at 1x with the new mix over a full length trial, because a
short test can look healthy and collapse after a minute or two:
```powershell
python run_tier.py --tier 1 --attempt 00-default --trials 1 --warmup 120 --duration 300 --force
```
Then in Ubuntu confirm there was no memory kill (no output means clean):
```bash
sudo journalctl -u postgresql@16-main --since "15 min ago" --no-pager | grep -i -E "OOM|killed"
```
If Tier 1 still cannot hold 1x, stop and talk it through before the real runs. Every tier must
run the same load and mix, so any change applies to all four.

## Part E: first baseline on each tier (about 2 hours)

Every attempt is judged against its tier's `00-default`, so these come first. `--force`
replaces the smoke results of the same name.
```powershell
foreach ($t in 4,3,2,1) { python run_tier.py --tier $t --attempt 00-default --force }
```
Each tier does 3 trials of 2 minutes warm-up plus 5 minutes measured, roughly 25 minutes.
Leave the PC alone while it runs. Afterward, for each tier read
`results\tiers\tierN-00-default\summary.md`:

- The `Stability` line should say under 15%. If it says NOT stable, close background apps,
  plug in, and rerun that tier.
- Read the warnings: past saturation, or high client lag.

Then build the table and charts:
```powershell
python report\collect.py
```
They land in `report\results.csv` and `report\*.png`.

## Each new attempt

The design is a 2x2 on two knobs per tier (`work_mem` and `random_page_cost`): attempt 01 changes both
(`01-working_mem-random_page_cost`), and 02 and 03 change each alone (see `docs/tier-study-plan.md`). Every knob value must stay inside that tier's ceiling, which is 66%
of the way to the next tier's default. The ceiling table and the values to use are in the same file.

1. Copy the tier's previous file, for example
   `attempts\tier4\00-default.conf` to `attempts\tier4\01-work-mem.conf`.
2. Edit the knobs and fill in the `# prediction:` and `# reasoning:` lines. The run refuses to
   start while either is blank. Every knob stays listed.
3. `python run_tier.py --tier 4 --attempt 01-work-mem`
4. `python report\collect.py`

To run one attempt on several tiers in a row, with preflight checks and a memory-kill check after
each tier (Tier 1 asks for Enter first, so run it attended):
```powershell
python scripts\run_attempt.py --attempt 02-work_mem --tiers 4 2
python scripts\run_attempt.py --attempt 02-work_mem --check-only   # checks only, runs nothing
```

Keep the two digit number at the start of each name, because the charts use it.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `connection refused` on 127.0.0.1:5433 | In Ubuntu run `sudo systemctl start postgresql@16-main`, or just rerun `run_tier.py`, which restarts it |
| `VERIFY FAILED` from `wsl_apply.py` | A setting or a CPU/memory cap didn't apply. Paste the message; don't ignore it |
| `systemd is off` | Add `[boot]` then `systemd=true` to `/etc/wsl.conf`, run `wsl --shutdown`, retry |
| `password authentication failed` | Rerun `python db/setup.py --admin-password password` after the Part B bootstrap |
| `results\tiers\... already exists` | Use a new attempt name, or add `--force` to replace it |
| Stability over 15% | Close other programs, plug in, rerun |
| `client lag p99` around 15 ms | The Windows timer fix isn't active; check you are on this repo's `loadgen/engine.py` |
| Python script says `No module named asyncpg` | `python -m pip install -r loadgen/requirements.txt` |
| WSL feels starved or the PC slows | Lower `memory` or `processors` in `.wslconfig`, then `wsl --shutdown` |
| `python` not found in Ubuntu | Every Python command except `wsl_apply.py` runs in PowerShell, not Ubuntu |
| `Could not get lock /var/lib/apt/lists/lock` during bootstrap | Another apt process is running, often right after a restart. Wait for it to finish, then rerun |
| `in-flight` keeps climbing during a run | Press Ctrl+C right away; the tier cannot keep up at this load |
| Run ends with `connection is closed`, or the next `run_tier.py` fails in `wsl_apply.py` with `psql ... exit status 2` | Postgres was stopped by the memory limit. See "Recovering a stuck Postgres" below |

## Recovering a stuck Postgres

If a tier runs out of memory, Linux's out-of-memory killer ends a Postgres process and systemd
stops the whole service. The stop can hang, and `run_tier.py` cannot restart a stopped server
(its first step needs a live connection). In Ubuntu:

```bash
sudo systemctl status postgresql@16-main --no-pager | head -8
```

If it says `deactivating (stop-sigterm)` or `Result: oom-kill`, clear it and start fresh:

```bash
sudo systemctl kill -s SIGKILL postgresql@16-main
sleep 3
sudo systemctl start postgresql@16-main
until pg_isready -p 5433; do sleep 5; done
sudo runuser -u postgres -- psql -p 5433 -XAtc "select datname from pg_database order by 1"
```

- The first line force-kills the leftover processes; the start line launches a fresh server,
  which runs crash recovery first (a few minutes under Tier 1's half-core cap).
- `pg_isready` loops until the server says `accepting connections`.
- The last line lists the databases. You need `concessions` and `concessions_golden`. If the
  snapshot is missing, rerun `generate.py` and `prepare.py` from Part C.

To check whether a run was killed by the memory limit:
```bash
sudo journalctl -u postgresql@16-main --since "30 min ago" --no-pager | grep -i -E "OOM|killed"
```
Treat any hit as a failed run, whatever the summary says.
