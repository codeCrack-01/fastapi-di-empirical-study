#!/usr/bin/env bash
# One command for the whole P3 rerun on the quiet lab host:
#
#   bash run_all.sh SERVER_CORES K6_CORES [K6_PATH]
#   bash run_all.sh 2,4 6
#
# It detaches from the terminal (closing the terminal or SSH session does not
# stop it), blocks system sleep, and runs:
#   setup (.venv from ./wheels, offline) -> host check -> model -> preflight
#   -> smoke -> pilot (rising rates until saturated) -> knee -> full run
#   -> results bundle.
# It stops at the first problem. results/STATUS says where it is or why it
# stopped; results/run_all.log has everything. To watch again later:
#   tail -f results/run_all.log
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$HERE"
mkdir -p results

if [ "${1:-}" != "--child" ]; then
    # ---------------------------------------------------------------- parent
    if [ $# -lt 2 ]; then
        echo "usage: bash run_all.sh SERVER_CORES K6_CORES [K6_PATH]" >&2
        echo "example: bash run_all.sh 2,4 6" >&2
        echo "pick cores from: bash host_check.sh" >&2
        exit 2
    fi
    if ! flock -n results/.lock true; then
        echo "another run_all.sh is already running here (results/.lock)." >&2
        echo "watch it with: tail -f results/run_all.log" >&2
        exit 2
    fi
    if [ -f results/run_all.log ]; then
        mkdir -p results/old
        mv results/run_all.log "results/old/run_all.log.$(date +%Y%m%d-%H%M%S)"
    fi
    INHIBIT=(systemd-inhibit --what=sleep:idle:handle-lid-switch --who=bench_p3
             --why="P3 benchmark running" --mode=block)
    if command -v systemd-inhibit >/dev/null 2>&1 && "${INHIBIT[@]}" true >/dev/null 2>&1; then
        :
    else
        INHIBIT=()
        echo "warning: cannot block system sleep (systemd-inhibit refused)." >&2
        echo "         Turn off automatic suspend in Settings > Power before leaving." >&2
        echo "         (A suspend during a cell is detected and stops the run.)" >&2
    fi
    setsid nohup "${INHIBIT[@]}" bash "$HERE/run_all.sh" --child "$@" \
        > results/run_all.log 2>&1 < /dev/null &
    CHILD=$!
    echo "started in the background (pid $CHILD); safe to close this terminal."
    echo "log:    $HERE/results/run_all.log"
    echo "status: $HERE/results/STATUS"
    echo "following the log now; Ctrl-C stops watching, not the run."
    echo
    sleep 1
    tail -n +1 --pid="$CHILD" -f results/run_all.log || true
    echo
    cat results/STATUS 2>/dev/null || true
    exit 0
fi

# ------------------------------------------------------------------- child
shift
exec 9> results/.lock
flock -n 9 || { echo "another run holds results/.lock"; exit 2; }

SERVER_CORES="$1"
K6_CORES="$2"
K6_PATH="${3:-$(command -v k6 || echo /usr/bin/k6)}"
PYTHON="${PYTHON:-$HERE/.venv/bin/python}"
MODEL_MB="${MODEL_MB:-100}"
export SERVER_CORES K6_CORES K6_PATH PYTHON
export BENCH_WARMUP_MS="${BENCH_WARMUP_MS:-5000}"
export BENCH_WINDOW_MS="${BENCH_WINDOW_MS:-20000}"
export BENCH_COOLDOWN_MS="${BENCH_COOLDOWN_MS:-5000}"
export P3_MODEL_PATH="${P3_MODEL_PATH:-$HERE/model.npy}"

STEP="start"
status() { printf '%s  %s\n' "$(date '+%F %T')" "$*" > results/STATUS; }
on_exit() {
    local rc=$?
    if [ $rc -ne 0 ]; then
        status "FAILED at step: $STEP (exit $rc). See results/run_all.log; fix the cause and rerun run_all.sh (it starts clean)."
        echo
        echo "################################################################"
        echo "FAILED at step: $STEP (exit $rc)"
        echo "Nothing from this run should be used. Fix the cause, then run"
        echo "  bash run_all.sh $SERVER_CORES $K6_CORES"
        echo "again; earlier outputs are moved to results/old/ automatically."
        echo "################################################################"
    fi
}
trap on_exit EXIT
step() { STEP="$1"; status "RUNNING: $1"; echo; echo "== $1 == $(date '+%F %T')"; }

echo "run_all.sh started $(date '+%F %T') on $(hostname)"
echo "SERVER_CORES=$SERVER_CORES K6_CORES=$K6_CORES K6_PATH=$K6_PATH MODEL_MB=$MODEL_MB"

# ---------------------------------------------------------------- setup
step "setup python environment"
venv_ok() {
    [ -x "$PYTHON" ] && "$PYTHON" - <<'PY' >/dev/null 2>&1
import importlib.metadata as m, sys
import fastapi, uvicorn, numpy  # noqa: F401  (must import, not just be listed)
pins = {}
for line in open("requirements.txt"):
    line = line.split("#")[0].strip()
    if "==" in line:
        k, v = line.split("==", 1); pins[k.strip()] = v.strip()
sys.exit(0 if all(m.version(k) == v for k, v in pins.items()) else 1)
PY
}
if venv_ok; then
    echo "using existing $PYTHON"
elif [ "$PYTHON" != "$HERE/.venv/bin/python" ]; then
    echo "error: PYTHON=$PYTHON lacks the pinned packages in requirements.txt" >&2
    exit 2
else
    command -v python3 >/dev/null || { echo "error: python3 not found" >&2; exit 2; }
    rm -rf .venv
    python3 -m venv .venv
    if [ -d wheels ] && .venv/bin/pip install -q --no-index --find-links wheels -r requirements.txt \
        && venv_ok; then
        echo "installed from bundled wheels (offline)"
    else
        echo "bundled wheels did not fit this python ($(python3 --version)); trying the internet"
        timeout 1200 .venv/bin/pip install -q --timeout 60 --retries 5 -r requirements.txt
        venv_ok || { echo "error: packages still not importable after install" >&2; exit 2; }
    fi
fi
"$PYTHON" -c "import importlib.metadata as m;print({p:m.version(p) for p in ['fastapi','starlette','uvicorn','anyio','numpy']})"

# ---------------------------------------------------------------- host
step "host check"
# Informational only: bounded, and it cannot stop the run.
timeout 120 bash host_check.sh 2>&1 | tee results/host_check.txt || echo "(host check incomplete)"

# ---------------------------------------------------------------- model
step "model (${MODEL_MB} MiB)"
if [ -f "$P3_MODEL_PATH" ] && "$PYTHON" prepare.py --mb "$MODEL_MB" --out "$P3_MODEL_PATH" --check \
        > results/prepare.txt 2>&1; then
    echo "existing model matches ${MODEL_MB} MiB"
else
    [ -f "$P3_MODEL_PATH" ] && echo "existing model does not match ${MODEL_MB} MiB; rebuilding"
    "$PYTHON" prepare.py --mb "$MODEL_MB" --out "$P3_MODEL_PATH" > results/prepare.txt 2>&1
fi
cat results/prepare.txt
EXPECT_MODEL_BYTES="$(stat -c %s "$P3_MODEL_PATH")"
export EXPECT_MODEL_BYTES

# ---------------------------------------------------------------- preflight
step "preflight (cores, tools, versions, memory, port)"
"$PYTHON" run.py --version p3_per_request,p3_startup --rate 1 --out /dev/null --preflight

# ---------------------------------------------------------------- runs
step "smoke"
bash run_p3.sh smoke

step "pilot"
bash run_p3.sh pilot

step "knee"
set +e
bash run_p3.sh knee | tee results/knee.txt
KNEE_RC=${PIPESTATUS[0]}
set -e
read -r _ BELOW AT ABOVE < <(grep '^FULL_RATES ' results/knee.txt | tail -n1 || true) || true
if [ "$KNEE_RC" -ne 0 ] || [ -z "${ABOVE:-}" ]; then
    echo "no knee found in the pilot; not guessing rates (see results/knee.txt)" >&2
    exit 3
fi

step "full run at $BELOW $AT $ABOVE r/s"
bash run_p3.sh full "$BELOW" "$AT" "$ABOVE"

# ---------------------------------------------------------------- bundle
# The measurements are complete and on disk at this point; a bundling problem
# must not turn a good run into a "FAILED" one, so this step only warns.
STEP="bundle"
echo; echo "== bundle == $(date '+%F %T')"
BUNDLE="p3_rerun_$(hostname)_$(date +%Y%m%d-%H%M).tar.gz"
DONE_MSG="DONE: full run at $BELOW $AT $ABOVE r/s."
status "$DONE_MSG Bundling results."
echo "$DONE_MSG"
STAGE=""
# Snapshot first: run_all.log is still being written, and tar fails on a file
# that changes while it is read.
if STAGE="$(mktemp -d)" && cp -a results "$STAGE/results" \
    && rm -rf "$STAGE/results/old" "$STAGE/results/.k6" "$STAGE/results/.lock" \
    && rm -f "$STAGE"/results/*.tar.gz \
    && tar -czf "results/$BUNDLE.part" -C "$STAGE" results \
    && mv "results/$BUNDLE.part" "results/$BUNDLE"; then
    status "$DONE_MSG Send back results/$BUNDLE"
    echo "Send back: $HERE/results/$BUNDLE"
else
    rm -f "results/$BUNDLE.part"
    status "$DONE_MSG Bundling failed; send back the whole results/ folder instead."
    echo "warning: could not build the bundle; send back the whole results/ folder"
fi
[ -n "$STAGE" ] && rm -rf "$STAGE"
STEP="done"
exit 0
