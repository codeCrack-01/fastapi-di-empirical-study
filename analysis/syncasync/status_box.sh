#!/usr/bin/env bash
# status_box.sh — read-only progress view of a running study. Run ON THE BOX.
#
# READ-ONLY. This only reads cells.csv and the process table. Do NOT kill
# anything: a mid-run kill breaks the run's timing budget and wastes cells.
# Resume exists for crashes, not for curiosity.
#
# Run ON THE BOX:  bash status_box.sh
set -uo pipefail
cd /root/study

CSV=results/main/cells.csv

# The denominator is read from the plan the run itself wrote, not hard-coded.
# It was previously a literal 768, which is the four-arm total and is simply
# wrong for the five-arm design (960) -- progress would have read 83% forever and
# the ETA would have been understated by 20%. run_matrix writes plan.json before
# its first cell, so it exists for any run worth watching.
PLAN=results/main/plan.json
if [ -f "$PLAN" ]; then
  # design_cells, not study_cells: a staged --only run writes study_cells as its
# own subset size, and using that as the denominator would report the run as
# 100% complete while most of the design was unmeasured. Falls back to
# study_cells for a plan.json written before Amendment 14.
TOTAL="$(python3 -c "
import json
d=json.load(open('$PLAN'))
print(d.get('design_cells') or d.get('study_cells') or d.get('n_study') or 0)
" 2>/dev/null || echo "")"
fi
TOTAL="${TOTAL:-${TOTAL_OVERRIDE:-768}}"

if [ ! -f "$CSV" ]; then
  echo "no run in progress ($CSV absent)"; exit 0
fi

echo "  study design: $TOTAL cells$( [ -f "$PLAN" ] && echo "  (from $PLAN)" )"

python3 - "$CSV" "$TOTAL" <<'PY'
import csv, sys, time, os
path, total = sys.argv[1], int(sys.argv[2])
rows = list(csv.DictReader(open(path)))
done = [r for r in rows if r.get("failed") == "0"]
bad  = [r for r in rows if r.get("failed") not in ("0", "")]
drift = [r for r in rows if r.get("is_drift") not in ("", "0", None)]
n = len(done)
frac = n / total if total else 0

# Elapsed from the wall_seconds the orchestrator recorded per cell, which is the
# honest measure -- wall-clock across ssh sessions would include the gaps.
spent = sum(float(r.get("wall_seconds") or 0) for r in rows)
elapsed = spent / 60
eta = (spent / n) * (total - n) / 60 if n else 0

def f(k, default=""):
    v = done[-1].get(k) if done else None
    return v if v not in (None, "") else default

print(f"  cells      {n}/{total}  ({frac*100:.1f}%)   failed={len(bad)}  drift-refs={len(drift)}")
print(f"  elapsed    {elapsed:6.1f} min   eta {eta:6.1f} min  ({eta/60:.1f} h)")
print(f"  last       {f('condition')} rep={f('rep')}  p99={f('cell_p99')}ms  "
      f"fid={f('load_fidelity')}  dropped={f('dropped_iterations')}")
if bad:
    last = bad[-1]
    print(f"  last FAIL  {last['condition']} rep={last['rep']} "
          f"attempt={last['attempt']} reason={last.get('failure_reason','')!r}")
    print(f"             ({len(bad)} failed of {len(rows)} rows; retried up to 3x)")

# Sanity: a null primary with good fidelity means the plumbing broke.
ghost = [r for r in done if not r.get("cell_p99")
         and r.get("load_fidelity") and float(r["load_fidelity"]) >= 0.95]
if ghost:
    print(f"  !! {len(ghost)} successful cells have NO latency sample -- "
          "the run should have halted. Investigate.")
else:
    print("  ok         every successful cell has a latency sample")
PY

echo
if pgrep -f "run_matrix.py" >/dev/null; then
  echo "  runner: active"
else
  echo "  runner: NOT running (finished, crashed, or never started)"
fi
echo "  load:    $(cat /proc/loadavg | cut -d' ' -f1-3)"
echo "  online cpus: $(tr -d '\n' < /sys/devices/system/cpu/online)"
echo
echo "  live row stream:  tail -f $CSV"