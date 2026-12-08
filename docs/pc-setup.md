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
Reboot if asked. On the first launch Ubuntu asks you to create a Linux username and password.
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

You only redo this if the data generator changes. You can close the Ubuntu window now.

## Part D: smoke tests (about 6 minutes)

Quick, small runs of the biggest and smallest tiers. Each `run_tier.py` call applies the tier
through WSL for you, then benchmarks.
```powershell
python run_tier.py --tier 4 --attempt 00-default --trials 1 --warmup 10 --duration 60
python run_tier.py --tier 1 --attempt 00-default --trials 1 --warmup 30 --duration 120
```
Open `results\tiers\tier4-00-default\summary.md` and `tier1-00-default` and check:

| Look for | Good |
|---|---|
| `error rate` and the errors column | 0 |
| Throughput | within about 5% of the target (about 55 tx/s at 1x) |
| `client lag p99` | under about 5 ms |
| Warnings at the bottom | none |

If Tier 1 can't keep up at 1x, stop and talk it through before the real runs. We would lower
the load for every tier, not just that one.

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

1. Copy the tier's previous file, for example
   `attempts\tier4\00-default.conf` to `attempts\tier4\01-work-mem.conf`.
2. Edit the knobs and fill in the `# prediction:` and `# reasoning:` lines. The run refuses to
   start while either is blank. Every knob stays listed.
3. `python run_tier.py --tier 4 --attempt 01-work-mem`
4. `python report\collect.py`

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
