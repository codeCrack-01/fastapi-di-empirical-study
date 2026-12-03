# Breaking-point rerun kit (self-contained)

Run on the **lab PC** (i7-14700, FastAPI 0.141.1). The dev box numbers
are not comparable.

## Setup (once per shell)
```bash
export PYTHON="$HOME/venv/bin/python"   # or ret_kit_01/.venv/bin/python
export K6_PATH=/usr/bin/k6
# k6 missing? sudo dnf install -y k6-v0.56.0-linux-amd64.rpm
```

## Run everything
```bash
cd bp_rerun_kit
./run_all.sh
```
This does: generate DB → knee search S1 → knee search S2 → verify ladder → grid.
Results land in `bp_rerun_kit/results/`. Send back `s1_knee.json`,
`s2_knee.json`, `bp_results.tsv`.

## Run manually (if you prefer)
```bash
cd bp_rerun_kit/bp_experiment
export BP_RESULTS_DIR="$PWD/results"; mkdir -p "$BP_RESULTS_DIR"
export REVIEWGATE_DB="$BP_RESULTS_DIR/reviewgate_ro.db"
$PYTHON make_benchmark_db.py --out "$REVIEWGATE_DB"

$PYTHON find_knee.py --app s1_sync_app:app --start 100 --precision 25 --out "$BP_RESULTS_DIR/s1_knee.json"
$PYTHON find_knee.py --app s2_sync_app:app --start 100 --precision 25 --out "$BP_RESULTS_DIR/s2_knee.json"

# verify the ladder shows fidelity dropping (~500-600 req/s), then:
S1=$(python3 -c "import json;print(json.load(open('$BP_RESULTS_DIR/s1_knee.json'))['knee'])")
S2=$(python3 -c "import json;print(json.load(open('$BP_RESULTS_DIR/s2_knee.json'))['knee'])")
$PYTHON run_bp_grid.py --s1-knee $S1 --s2-knee $S2 --reps 3 --out "$BP_RESULTS_DIR/bp_results.tsv"
```

## Important
- The old kits on the drive (`kit_fix/`, `ret_kit_01/`) have the UNFIXED
  find_knee.py (defaults --start 1000), which reports a bogus knee of 6000.
  Use THIS kit's find_knee.py only.
- The heavy app saturates around 500-600 req/s. If your ladder shows fidelity
  1.0 up to 1000000, you are on the wrong app (chain-depth `app:app`) or a
  missing DB.
- Do not lower the fidelity floor (0.98) and do not reuse the saturated grid.
- `REVIEWGATE_DB` must point at the freshly generated 37 KB file.
