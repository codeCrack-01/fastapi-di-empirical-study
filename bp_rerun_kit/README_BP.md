# Breaking-Point Experiment Kit

## What this does
1. Finds the breaking point (knee) for S1 (direct) and S2 (Depends) sync apps
2. Runs a grid at 0.75, 1.0, 1.25, 1.5x each knee
3. 3 reps per cell, ~48 cells total, ~40 minutes

## Contents
- bp_experiment/find_knee.py — breaking-point search
- bp_experiment/run_bp_grid.py — grid runner
- bp_experiment/s1_sync_app.py — S1 (direct resolution) sync app
- bp_experiment/s2_sync_app.py — S2 (Depends) sync app
- bp_experiment/core_read.py — shared data layer
- bp_experiment/make_benchmark_db.py — generates the read-only DB the apps need
- bp_experiment/k6/harness.js — k6 harness (from ReviewGate-R)

## Preferred usage (one command, both kits, one folder)
From the parent folder containing both kits:

```bash
./run_all.sh                 # auto-detects the LiveUSB DATA partition
./run_all.sh --fast          # short smoke run first
```

## Manual usage (single kit)
The read-only database is **not** shipped in the zip; generate it first:

```bash
cd bp_kit/bp_experiment
python3 make_benchmark_db.py --out results/reviewgate_ro.db
export REVIEWGATE_DB="$PWD/results/reviewgate_ro.db"

python find_knee.py --app s1_sync_app:app --port 8799 --start 1000 --step 500 --max 10000 --out s1_knee.json
python find_knee.py --app s2_sync_app:app --port 8799 --start 1000 --step 500 --max 10000 --out s2_knee.json
python run_bp_grid.py --s1-knee 6000 --s2-knee 5000 --port 8799 --reps 3 --out bp_results.tsv
```

Set `PYTHON` and `K6_PATH` if they are not on `PATH`. All cell logs/summaries
can be redirected with `BP_RESULTS_DIR`. Core pinning defaults to `0,2,4` for
the server and `6` for k6; override with `BP_SERVER_CORES` / `BP_K6_CORES` if
those CPUs do not exist on the machine.

## Requirements
- Python 3.11+ with fastapi, uvicorn, anyio
- k6 v2.x
- taskset (optional; skipped when unavailable)
