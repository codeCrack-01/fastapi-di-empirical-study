# Fix-rerun kit (chain depth + breaking point)

Run this on the **lab PC** (i7-14700, FastAPI 0.141.1). The local development
box is a different machine and its numbers are not comparable.

All commands assume you unzipped this folder and `cd`'d into it. Set `PYTHON`
once per shell:

```bash
export PYTHON="$HOME/venv/bin/python"     # adjust to the lab venv
export K6_PATH=/usr/bin/k6
```

---

## 1. Chain-depth rerun (~50 min)

Fixes the depth-2 block effect. Adds a depth-1 baseline, randomizes all cells
with a fixed seed, interleaves the ten repetitions, and inserts five drift
references. Every observation is written; nothing is trimmed.

```bash
cd chain_depth_kit/chain_depth
export CHAIN_RESULTS_DIR="$PWD/results_v2"
mkdir -p "$CHAIN_RESULTS_DIR"

$PYTHON run_chain_depth.py --out "$CHAIN_RESULTS_DIR/results_chain_depth_v2.tsv" \
    --seed 20261124
```

Optional subset runs (e.g. if interrupted):

```bash
$PYTHON run_chain_depth.py --only sync  --out "$CHAIN_RESULTS_DIR/sync.tsv"  --seed 20261124
$PYTHON run_chain_depth.py --only async --out "$CHAIN_RESULTS_DIR/async.tsv" --seed 20261124
$PYTHON run_chain_depth.py --only ref   --out "$CHAIN_RESULTS_DIR/ref.tsv"   --seed 20261124
```

What it runs:

| Model | Depths | Rates | Reps |
|---|---|---|---|
| sync | 1, 2 | 600, 900 | 10 |
| async | 2, 7 | 900 | 10 |
| drift reference (sync, depth 1, 600) | — | — | 5 |

Sync chains use synchronous intermediate dependencies; the async control makes
those same hops `async def`. The leaf `get_db()` stays synchronous and does the
same single SQLite count in both models, so the contrast isolates the
per-hop threadpool dispatch. Windows are warm-up 10 s, measured 30 s,
cooldown 10 s per cell.

**Send back:** `results_chain_depth_v2.tsv`, plus `results_v2/` if convenient.

---

## 2. Breaking-point knee search (~15 min)

The old search started at 1,000 req/s, where the heavy app already had
fidelity 0.40–0.56. The new one starts at 100, doubles, then bisects to 25
req/s. The floor is restored to 0.98.

```bash
cd bp_kit/bp_experiment
export BP_RESULTS_DIR="$PWD/results_v2"
mkdir -p "$BP_RESULTS_DIR"

$PYTHON make_benchmark_db.py --out "$BP_RESULTS_DIR/reviewgate_ro.db"
export REVIEWGATE_DB="$BP_RESULTS_DIR/reviewgate_ro.db"

$PYTHON find_knee.py --app s1_sync_app:app --start 100 --precision 25 \
    --out "$BP_RESULTS_DIR/s1_knee.json"
$PYTHON find_knee.py --app s2_sync_app:app --start 100 --precision 25 \
    --out "$BP_RESULTS_DIR/s2_knee.json"
```

Read the printed `Knee for ...: N req/s` values. If a knee is `None` even at
100 req/s, stop and report that — do not force the grid.

**Send back:** both `*_knee.json` files.

---

## 3. Breaking-point grid (~35 min, only if both knees were found)

Pass the two knee values printed above:

```bash
$PYTHON run_bp_grid.py --s1-knee <S1_KNEE> --s2-knee <S2_KNEE> \
    --reps 3 --out "$BP_RESULTS_DIR/bp_results.tsv"
```

Cells with median fidelity below 0.98 are saturated; the paper excludes them
from latency comparisons but reports them with their achieved throughput.

**Send back:** `bp_results.tsv`.

---

## What not to do

- Do not remove the high depth-2 block from the first run by hand. That run is
  superseded by the rerun, and both are described in the paper.
- Do not change the fidelity floor to make a knee appear.
- Do not reuse `results_chain_depth.tsv` from the first run for the depth-1 or
  async rows; it contains neither.
