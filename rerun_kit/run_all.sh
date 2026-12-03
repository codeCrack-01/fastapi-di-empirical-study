#!/usr/bin/env bash
# run_all.sh -- full pipeline for the lab PC (live OS, fresh each boot).
# Run from the rerun_kit/ directory after unzipping.
set -euo pipefail

DATA_DIR="${DATA_DIR:-$PWD/results}"
mkdir -p "$DATA_DIR" "$DATA_DIR/cells"

export PYTHON="${PYTHON:-$HOME/venv/bin/python}"
export K6_PATH="${K6_PATH:-/usr/bin/k6}"
export BP_RESULTS_DIR="$DATA_DIR"
export CHAIN_RESULTS_DIR="$DATA_DIR"
export CHAIN_APP_DIR="$PWD/chain_depth_kit/chain_depth"
export REVIEWGATE_DB="$DATA_DIR/reviewgate_ro.db"

echo "=== 0. tools ==="
"$PYTHON" --version
k6 version | head -1

echo "=== 1. generate benchmark DB ==="
"$PYTHON" bp_kit/bp_experiment/make_benchmark_db.py --out "$REVIEWGATE_DB"

echo "=== 2. knee search S1 ==="
"$PYTHON" bp_kit/bp_experiment/find_knee.py --app s1_sync_app:app --start 100 --precision 25 \
  --out "$DATA_DIR/s1_knee.json" || { echo "S1 knee failed"; exit 1; }
S1_KNEE=$(python3 -c "import json,sys; print(json.load(open('$DATA_DIR/s1_knee.json'))['knee'])")
echo "S1 knee = $S1_KNEE"

echo "=== 3. knee search S2 ==="
"$PYTHON" bp_kit/bp_experiment/find_knee.py --app s2_sync_app:app --start 100 --precision 25 \
  --out "$DATA_DIR/s2_knee.json" || { echo "S2 knee failed"; exit 1; }
S2_KNEE=$(python3 -c "import json,sys; print(json.load(open('$DATA_DIR/s2_knee.json'))['knee'])")
echo "S2 knee = $S2_KNEE"

if [ "$S1_KNEE" = "0" ] || [ "$S2_KNEE" = "0" ]; then
  echo "ERROR: a knee was not found. Aborting before the grid."
  echo "Check $DATA_DIR/cells/*.log and the k6 summaries."
  exit 1
fi

echo "=== 4. chain-depth rerun ==="
mkdir -p "$DATA_DIR/chain_depth"
cd chain_depth_kit/chain_depth
export CHAIN_RESULTS_DIR="$DATA_DIR/chain_depth"
"$PYTHON" run_chain_depth.py --out "$DATA_DIR/results_chain_depth_v2.tsv" --seed 20261124
cd "$OLDPWD"

echo "=== 5. breaking-point grid ==="
cd bp_kit/bp_experiment
"$PYTHON" run_bp_grid.py --s1-knee "$S1_KNEE" --s2-knee "$S2_KNEE" --reps 3 \
  --out "$DATA_DIR/bp_results.tsv"
cd "$OLDPWD"

echo "=== DONE ==="
echo "Send back: $DATA_DIR/results_chain_depth_v2.tsv $DATA_DIR/s1_knee.json $DATA_DIR/s2_knee.json $DATA_DIR/bp_results.tsv"
