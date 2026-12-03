#!/usr/bin/env bash
# run_all.sh -- breaking-point rerun, self-contained.
# Run from the bp_rerun_kit/ directory after unzipping.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA_DIR="${DATA_DIR:-$HERE/results}"
mkdir -p "$DATA_DIR" "$DATA_DIR/cells"

export PYTHON="${PYTHON:-$HOME/venv/bin/python}"
export K6_PATH="${K6_PATH:-/usr/bin/k6}"
export BP_RESULTS_DIR="$DATA_DIR"
export REVIEWGATE_DB="$DATA_DIR/reviewgate_ro.db"

cd "$HERE/bp_experiment"

echo "=== 0. tools ==="
"$PYTHON" --version
k6 version | head -1

echo "=== 1. generate benchmark DB ==="
"$PYTHON" make_benchmark_db.py --out "$REVIEWGATE_DB"

echo "=== 2. knee search S1 (start 100, doubles, bisects to 25) ==="
"$PYTHON" find_knee.py --app s1_sync_app:app --start 100 --precision 25 \
  --out "$DATA_DIR/s1_knee.json" || { echo "S1 knee search failed"; exit 1; }
S1_KNEE=$(python3 -c "import json; print(json.load(open('$DATA_DIR/s1_knee.json'))['knee'])")
echo "S1 knee = $S1_KNEE"

echo "=== 3. knee search S2 ==="
"$PYTHON" find_knee.py --app s2_sync_app:app --start 100 --precision 25 \
  --out "$DATA_DIR/s2_knee.json" || { echo "S2 knee search failed"; exit 1; }
S2_KNEE=$(python3 -c "import json; print(json.load(open('$DATA_DIR/s2_knee.json'))['knee'])")
echo "S2 knee = $S2_KNEE"

if [ "$S1_KNEE" = "0" ] || [ "$S2_KNEE" = "0" ] || [ "$S1_KNEE" = "None" ] || [ "$S2_KNEE" = "None" ]; then
  echo "ERROR: a knee was not found (S1=$S1_KNEE, S2=$S2_KNEE). Aborting before the grid."
  echo "Inspect $DATA_DIR/cells/*.log and the k6 summaries."
  exit 1
fi

echo "=== 4. verify the ladder ==="
python3 -c "
import json
for f in ['$DATA_DIR/s1_knee.json','$DATA_DIR/s2_knee.json']:
    d=json.load(open(f)); print(f, 'knee=',d['knee'])
    for r in d['results']: print('   ', r['rate'], round(r['fidelity'],3))
"

echo "=== 5. breaking-point grid (3 reps per cell) ==="
"$PYTHON" run_bp_grid.py --s1-knee "$S1_KNEE" --s2-knee "$S2_KNEE" --reps 3 \
  --out "$DATA_DIR/bp_results.tsv"

echo "=== DONE ==="
echo "Send back: $DATA_DIR/s1_knee.json $DATA_DIR/s2_knee.json $DATA_DIR/bp_results.tsv"
echo "Plus $DATA_DIR/cells/ if you want per-cell logs."
