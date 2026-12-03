#!/usr/bin/env bash
# Runs the whole mechanism kit: preflight, then hop count, then limiter sweep.
# Usage:  PYTHON=/path/to/venv/bin/python ./run_all.sh
#         HOP_REPS=3 ./run_all.sh          # shorter hop-count run (about 20 min)
set -euo pipefail

KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${PYTHON:-python3}"
cd "$KIT"

"$PY" preflight.py
"$PY" hop_count/run_hop_count.py
"$PY" limiter_sweep/run_limiter_sweep.py

echo
echo "Done. Send back the contents of: $KIT/results/"
