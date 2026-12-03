#!/usr/bin/env bash
# remote/linux/run_s3_census.sh — run the S3/S4 population census on a Lium/RunPod box.
#
# Mirrors setup_runpod.sh conventions, but drives analysis/llm_census.py (which is
# per-repo resumable: it appends to analysis/out/census_out.jsonl and skips repos
# already present).
#
# Handoff contract:
#   - the local machine ships:  analysis/llm_census.py, analysis/novelty/client.py,
#     analysis/novelty/executor.py, analysis/out/census_input/, remote/job_s3.json
#   - this script: installs tools, ensures ollama, pulls qwen3:14b, snapshots the
#     executor, then drives the census (resumable across power cuts).
#   - after success it prints the MUST-DOWNLOAD checklist (outputs + snapshot).
#
# Usage (in the extracted job dir):
#   ./remote/linux/run_s3_census.sh   [MODEL=… from job_s3.json or arg]
set -uo pipefail

export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"

JobDir="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$JobDir"
MODEL="${1:-qwen3:14b}"
Endpoint="${OLLAMA_HOST:-http://localhost:11434}"

echo "[s3census] job dir: $JobDir (model=$MODEL)"

# 0. required CLI tools
if ! command -v curl >/dev/null 2>&1 || ! command -v unzip >/dev/null 2>&1 \
   || ! command -v tmux >/dev/null 2>&1 || ! command -v pip3 >/dev/null 2>&1; then
    echo "[s3census] installing tools (apt-get) ..."
    apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq \
        curl unzip tmux ca-certificates python3-pip || echo "[s3census] WARN: apt install incomplete."
fi

# 1. python + requests
command -v python3 >/dev/null 2>&1 || { echo "[s3census] ERROR: python3 missing" >&2; exit 1; }
python3 -m pip install --quiet requests 2>/dev/null \
    || echo "[s3census] WARN: requests install failed (needed by client.py)."

# 2. ollama
if ! command -v ollama >/dev/null 2>&1; then
    echo "[s3census] installing ollama binary ..."
    curl -fsSL https://ollama.com/install.sh -o /tmp/ollama-install.sh || { echo "ERROR: fetch ollama" >&2; exit 1; }
    sh /tmp/ollama-install.sh || { echo "ERROR: install ollama" >&2; exit 1; }
fi

# 3. ollama server up
if ! curl -fsS "$Endpoint/api/tags" >/dev/null 2>&1; then
    echo "[s3census] starting ollama serve ..."
    (nohup ollama serve >/tmp/ollama-serve.log 2>&1 &)
    for _ in $(seq 1 60); do
        curl -fsS "$Endpoint/api/tags" >/dev/null 2>&1 && break
        sleep 2
    done
fi
curl -fsS "$Endpoint/api/tags" >/dev/null 2>&1 \
    || { echo "[s3census] ERROR: ollama unreachable at $Endpoint" >&2; exit 1; }

# 4. pull
echo "[s3census] pulling $MODEL ..."
OLLAMA_HOST="$Endpoint" ollama pull "$MODEL"

# 5. executor snapshot (paper provenance)
{
    date -u +"snapshot_utc=%Y-%m-%dT%H:%M:%SZ"
    echo "host=$(hostname) | $(uname -srm)"
    echo "cpu_threads=$(nproc)"
    grep -m1 "model name" /proc/cpuinfo || true
    grep -E "MemTotal|MemAvailable" /proc/meminfo || true
    nvidia-smi --query-gpu=name,memory.total,driver_version,power.limit --format=csv,noheader || true
    echo "ollama=$(ollama --version 2>/dev/null || echo '?')"
    echo "model=$(ollama show "$MODEL" | tr '\n' ';')"
} | tee "$JobDir/env_snapshot.txt"

# 6. drive the census (resumable)
echo "[s3census] === driver: python3 analysis/llm_census.py --out analysis/out/census_out.jsonl ==="
set +e
OLLAMA_HOST="$Endpoint" python3 analysis/llm_census.py \
    --model "$MODEL" \
    --out analysis/out/census_out.jsonl \
    --num-ctx 8192 2>&1 | tee -a "$JobDir/census_run.log"
RC=${PIPESTATUS[0]}
set -e

echo
echo "[s3census] driver exit=$RC"
echo "records=$(wc -l < "$JobDir/analysis/out/census_out.jsonl" 2>/dev/null || echo 0) / expected 2179"
echo
echo "!! BEFORE TERMINATING, download everything from:"
echo "    $JobDir"
echo "  on another terminal:"
echo "    tar -C \"$JobDir\" -czf census_out.tar.gz analysis/out/census_out.jsonl env_snapshot.txt census_run.log"
echo "  copy census_out.tar.gz back to the repo root, verify it extracts, THEN terminate."
echo "  If exit !=0 (e.g. boot bounced), re-run this script: it resumes at the first unlabeled repo."
exit "$RC"