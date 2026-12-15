#!/usr/bin/env bash
# Safe driver for the pattern 3 benchmark.
#
#   bash run_p3.sh pilot
#   bash run_p3.sh knee
#   bash run_p3.sh full BELOW AT ABOVE
#
# `full` refuses to start unless all three rates are positive integers and
# BELOW < AT < ABOVE. This prevents the empty-string rate that comes from an
# unset KNEE variable in the older runbook block.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

PYTHON="${PYTHON:-$HERE/.venv/bin/python}"
SERVER_CORES="${SERVER_CORES:-2,4}"
K6_CORES="${K6_CORES:-6}"
K6_PATH="${K6_PATH:-/usr/bin/k6}"
BENCH_WARMUP_MS="${BENCH_WARMUP_MS:-5000}"
BENCH_WINDOW_MS="${BENCH_WINDOW_MS:-20000}"
BENCH_COOLDOWN_MS="${BENCH_COOLDOWN_MS:-5000}"
P3_MODEL_PATH="${P3_MODEL_PATH:-$HERE/model.npy}"

export PYTHON SERVER_CORES K6_CORES K6_PATH
export BENCH_WARMUP_MS BENCH_WINDOW_MS BENCH_COOLDOWN_MS P3_MODEL_PATH

mkdir -p results

need_int() {
    local name="$1" value="${2:-}"
    case "$value" in
        ''|*[!0-9]*)
            echo "error: $name must be a positive integer, got '$value'" >&2
            echo "usage: bash run_p3.sh full BELOW AT ABOVE" >&2
            exit 2
            ;;
    esac
    if [ "$value" -le 0 ]; then
        echo "error: $name must be greater than zero, got $value" >&2
        exit 2
    fi
}

pilot() {
    local out="results/p3_pilot_low.tsv"
    rm -f "$out"
    for r in 5 10 20 40 80 120 160; do
        echo "=== pilot ${r} rps ==="
        "$PYTHON" run.py --version p3_per_request --rate "$r" --reps 1 \
            --drift-every 0 --out "$out"
    done
    echo
    echo "wrote $out"
    echo "send this file back, then run: bash run_p3.sh knee"
}

knee() {
    local out="results/p3_pilot_low.tsv"
    if [ ! -f "$out" ]; then
        echo "error: $out not found; run 'bash run_p3.sh pilot' first" >&2
        exit 2
    fi
    "$PYTHON" - "$out" <<'PY'
import csv, statistics, sys

by_rate = {}
skipped = {}
for r in csv.DictReader(open(sys.argv[1], newline=""), delimiter="\t"):
    if r.get("error"):
        continue
    try:
        p99 = float(r["p99"])
    except (TypeError, ValueError):
        skipped[int(r["rate"])] = skipped.get(int(r["rate"]), 0) + 1
        continue
    if p99 <= 0:
        skipped[int(r["rate"])] = skipped.get(int(r["rate"]), 0) + 1
        continue
    by_rate.setdefault(int(r["rate"]), []).append((r, p99))

if not by_rate:
    raise SystemExit("no usable rows in the pilot file")

print(f"{'rate':>6} {'p99 med':>9} {'p99 min':>9} {'p99 max':>9} "
      f"{'ach med':>9} {'dropped':>8}")
table = []
for rate in sorted(by_rate):
    rr = by_rate[rate]
    p99 = [x[1] for x in rr]
    ach = [float(r["rate_achieved"]) for r, _ in rr]
    drop = [int(float(r["dropped"] or 0)) for r, _ in rr]
    med = statistics.median(p99)
    table.append((rate, med, statistics.median(ach), max(drop)))
    print(f"{rate:6d} {med:9.1f} {min(p99):9.1f} {max(p99):9.1f} "
          f"{statistics.median(ach):9.1f} {max(drop):8d}")

for rate, n in sorted(skipped.items()):
    print(f"note: {n} row(s) at {rate} rps had no completed request and are excluded")

stable = [t for t in table if t[2] >= 0.98 * t[0]]
if stable:
    baseline = min(t[1] for t in stable)
else:
    baseline = min(t[1] for t in table)
    print("note: no rate met 98% of offered; baseline is the lowest observed p99")
threshold = max(2.0 * baseline, baseline + 25.0)
knee = None
for rate, med, ach, _drop in table:
    if ach < 0.98 * rate or med > threshold:
        knee = rate
        break

print()
print(f"baseline p99 {baseline:.1f} ms, latency threshold {threshold:.1f} ms")
if knee is None:
    print("no knee inside the tested range; extend the pilot upward")
else:
    print(f"suggested knee {knee} rps")
    print(f"full run: bash run_p3.sh full {max(1, knee // 2)} {knee} {knee * 2}")
PY
}

full() {
    local below="${1:-}" at="${2:-}" above="${3:-}"
    need_int below "$below"
    need_int at "$at"
    need_int above "$above"
    if [ "$below" -ge "$at" ] || [ "$at" -ge "$above" ]; then
        echo "error: require BELOW < AT < ABOVE, got $below $at $above" >&2
        exit 2
    fi
    local out="results/p3_full.tsv"
    rm -f "$out"
    for v in p3_per_request p3_startup; do
        for r in "$below" "$at" "$above"; do
            echo "=== $v ${r} rps ==="
            "$PYTHON" run.py --version "$v" --rate "$r" --reps 10 \
                --drift-every 10 --out "$out"
        done
    done
    echo
    echo "wrote $out"
}

case "${1:-}" in
    pilot) pilot ;;
    knee) knee ;;
    full) shift; full "${1:-}" "${2:-}" "${3:-}" ;;
    *)
        echo "usage: bash run_p3.sh pilot | knee | full BELOW AT ABOVE" >&2
        exit 2
        ;;
esac
