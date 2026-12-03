#!/usr/bin/env python3
"""Limiter sweep: find the S1 knee with the worker-thread limit set to 8, 16, and 40.

Each limit runs the same doubling-and-bisection knee search used for the
breaking-point result (find_knee.py, floor 0.98, precision 25 req/s). The limit is
passed to the app as THREAD_LIMIT. Limit 8 is the setting the measured knees
(S1 600, S2 500 req/s) were taken at, so it is the baseline.

Reading the result:
  knee rises with the limit  -> the worker-thread pool is the bottleneck
  knee stays flat           -> the cost is per-call handoff, not pool size
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
EXP = Path(__file__).resolve().parent / "bp_experiment"
RESULTS = KIT / "results" / "limiter"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--limits", type=int, nargs="+", default=[8, 16, 40])
    ap.add_argument("--start", type=int, default=100)
    ap.add_argument("--max", type=int, default=10000)
    ap.add_argument("--precision", type=int, default=25)
    args = ap.parse_args()

    RESULTS.mkdir(parents=True, exist_ok=True)
    db = RESULTS / "reviewgate_ro.db"
    if not db.exists():
        subprocess.run([sys.executable, str(EXP / "make_benchmark_db.py"), "--out", str(db)], check=True)

    knees = {}
    for limit in args.limits:
        out = RESULTS / f"knee_limit_{limit}.json"
        env = {**os.environ,
               "THREAD_LIMIT": str(limit),
               "REVIEWGATE_DB": str(db),
               "BP_RESULTS_DIR": str(RESULTS / f"cells_limit_{limit}"),
               "PYTHON": sys.executable}
        print(f"=== worker-thread limit {limit} ===", flush=True)
        r = subprocess.run([sys.executable, str(EXP / "find_knee.py"), "--app", "s1_sync_app:app",
                            "--start", str(args.start), "--max", str(args.max),
                            "--precision", str(args.precision), "--out", str(out)],
                           cwd=str(EXP), env=env)
        if r.returncode != 0 or not out.exists():
            print(f"  limit {limit}: no knee found (see {RESULTS / f'cells_limit_{limit}'})", file=sys.stderr)
            knees[limit] = None
        else:
            knees[limit] = json.loads(out.read_text())["knee"]
            print(f"  limit {limit}: knee = {knees[limit]} req/s", flush=True)

    print("\nlimit  knee (req/s)")
    for limit in args.limits:
        print(f"{limit:>5}  {knees[limit]}")
    return 0 if all(v is not None for v in knees.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
