#!/usr/bin/env bash
# Driver for the pattern 3 benchmark. Normally called by run_all.sh.
#
#   bash run_p3.sh smoke                  # both versions, 5 r/s, short window
#   bash run_p3.sh pilot                  # p3_per_request, rising rates until saturated
#   bash run_p3.sh knee                   # print the knee and the full-run rates
#   bash run_p3.sh full BELOW AT ABOVE    # 2 versions x 3 rates x 10 reps, randomized
#
# Needs SERVER_CORES and K6_CORES in the environment (run_all.sh sets them).
# Any earlier output of the same step is moved to results/old/, never mixed in.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"

export PYTHON="${PYTHON:-$HERE/.venv/bin/python}"
export BENCH_WARMUP_MS="${BENCH_WARMUP_MS:-5000}"
export BENCH_WINDOW_MS="${BENCH_WINDOW_MS:-20000}"
export BENCH_COOLDOWN_MS="${BENCH_COOLDOWN_MS:-5000}"
export P3_MODEL_PATH="${P3_MODEL_PATH:-$HERE/model.npy}"
: "${SERVER_CORES:?set SERVER_CORES (e.g. 2,4); see host_check.sh}"
: "${K6_CORES:?set K6_CORES (e.g. 6); see host_check.sh}"
export SERVER_CORES K6_CORES

# Rates for the pilot ladder. It stops at the first saturated rate.
PILOT_RATES=(5 10 20 40 80 120 160 240 320 480 640 960 1280)

mkdir -p results

if [ ! -x "$PYTHON" ]; then
    echo "error: PYTHON not executable: $PYTHON (run run_all.sh, which builds .venv)" >&2
    exit 2
fi

archive() {  # move earlier outputs of one step aside so rows never mix
    local stem="$1" stamp f moved=0
    stamp="$(date +%Y%m%d-%H%M%S)"
    for f in "results/$stem.tsv" "results/$stem.meta.json" "results/$stem.drift.tsv"; do
        if [ -e "$f" ]; then
            mkdir -p results/old
            mv "$f" "results/old/$(basename "$f").$stamp"
            moved=1
        fi
    done
    if [ -d "results/logs/$stem" ]; then
        mkdir -p results/old
        mv "results/logs/$stem" "results/old/logs_$stem.$stamp"
        moved=1
    fi
    if [ "$moved" = 1 ]; then echo "moved earlier $stem output to results/old/"; fi
    return 0
}

need_int() {
    local name="$1" value="${2:-}"
    case "$value" in
        ''|*[!0-9]*|0*)
            echo "error: $name must be a positive integer, got '$value'" >&2
            echo "usage: bash run_p3.sh full BELOW AT ABOVE" >&2
            exit 2
            ;;
    esac
}

smoke() {
    archive smoke
    BENCH_WARMUP_MS=2000 BENCH_WINDOW_MS=5000 BENCH_COOLDOWN_MS=1000 \
        "$PYTHON" run.py --version p3_per_request,p3_startup --rate 5 --reps 1 \
        --strict-rate 5 --out results/smoke.tsv
}

pilot() {
    local out="results/p3_pilot_low.tsv" r
    archive p3_pilot_low
    for r in "${PILOT_RATES[@]}"; do
        echo "=== pilot ${r} r/s ==="
        "$PYTHON" run.py --version p3_per_request --rate "$r" --reps 1 --out "$out"
        if "$PYTHON" knee.py last-saturated "$out"; then
            echo "pilot: ${r} r/s is saturated; stopping the ladder"
            return 0
        fi
    done
    echo "pilot: no saturation up to ${PILOT_RATES[-1]} r/s"
}

knee() {
    local out="results/p3_pilot_low.tsv"
    if [ ! -f "$out" ]; then
        echo "error: $out not found; run 'bash run_p3.sh pilot' first" >&2
        exit 2
    fi
    "$PYTHON" knee.py analyze "$out"
}

full() {
    local below="${1:-}" at="${2:-}" above="${3:-}"
    need_int BELOW "$below"
    need_int AT "$at"
    need_int ABOVE "$above"
    if [ "$below" -ge "$at" ] || [ "$at" -ge "$above" ]; then
        echo "error: require BELOW < AT < ABOVE, got $below $at $above" >&2
        exit 2
    fi
    archive p3_full
    # One randomized schedule over all 60 cells. BELOW is expected below
    # capacity, so a saturated BELOW cell stops the run. The fixed drift cell
    # (p3_per_request at BELOW) runs after every 10 cells -> p3_full.drift.tsv.
    "$PYTHON" run.py --version p3_per_request,p3_startup \
        --rate "$below,$at,$above" --reps 10 --strict-rate "$below" \
        --drift-every 10 --drift-version p3_per_request --drift-rate "$below" \
        --out results/p3_full.tsv
}

case "${1:-}" in
    smoke) smoke ;;
    pilot) pilot ;;
    knee) knee ;;
    full) shift; full "${1:-}" "${2:-}" "${3:-}" ;;
    *)
        echo "usage: bash run_p3.sh smoke | pilot | knee | full BELOW AT ABOVE" >&2
        exit 2
        ;;
esac
