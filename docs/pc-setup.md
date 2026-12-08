# Setting up the PC

## Where to run commands
Run everything from the repository folder, for example
`C:\Users\Tatem\Documents\honors_option\Bridgeforth-Database-Optimization-Honors-Option-Project`.
In Ubuntu that folder is
`/mnt/c/Users/Tatem/Documents/honors_option/Bridgeforth-Database-Optimization-Honors-Option-Project`.
You also need Python on Windows. Review `docs/tier-study-plan.md` before running anything.

## Install and load

Postgres runs inside Ubuntu (WSL2) so each tier can be capped. The load generator runs on
Windows, outside those caps. Run commands from this folder.

1. PowerShell (Administrator): `wsl --install -d Ubuntu-24.04`, then reboot if asked.
2. Create `%UserProfile%\.wslconfig`, then run `wsl --shutdown`:
   ```
   [wsl2]
   memory=12GB
   processors=8
   swap=0
   ```
3. In Ubuntu, from this folder (under /mnt/c/...): `sudo bash scripts/wsl_bootstrap.sh`
4. In Ubuntu, switch to Tier 4 so loading is fast and pg_stat_statements is preloaded:
   `sudo python3 scripts/wsl_apply.py --tier 4 --attempt attempts/tier4/00-default.conf`
   It must end with `tier 4 ready`. Keep this Ubuntu window open through step 6.
5. PowerShell:
   ```powershell
   python -m pip install -r loadgen/requirements.txt
   python db/setup.py --admin-password password
   ```
6. PowerShell:
   ```powershell
   $db = "postgresql://concessions:concessions@127.0.0.1:5433/concessions"
   python datagen/generate.py --dsn $db --scale 2.0 --truncate
   python loadgen/prepare.py --dsn $db
   ```
7. Smoke test the largest and smallest tiers:
   ```powershell
   python run_tier.py --tier 4 --attempt 00-default --trials 1 --warmup 10 --duration 60
   python run_tier.py --tier 1 --attempt 00-default --trials 1 --warmup 30 --duration 120
   ```
   Check errors, throughput against target, and that client lag p99 is a few ms.
8. Real runs (the force option replaces the smoke results):
   `python run_tier.py --tier 4 --attempt 00-default --force`

## Each new attempt
1. Copy the previous file, for example `attempts/tier4/00-default.conf` to `01-work-mem.conf`.
2. Edit the knobs and fill in `# prediction:` and `# reasoning:`.
3. `python run_tier.py --tier 4 --attempt 01-work-mem`
4. `python report/collect.py`

Keep the two digit number at the start of each name; the charts use it.
