#!/usr/bin/env bash
# sync_to_box.sh — push the study tree to the box and set up the runtime.
#
# The repo path contains an apostrophe (Fall'26), which breaks naive quoting
# over ssh, so the transfer goes through a tar pipe assembled here.
#
# Box env must match the pre-registration: Python 3.12, k6 v2.2.0.

set -euo pipefail
REPO="/home/zain_khan/Documents/Fall'26/research_fastapi"
SRC="$REPO/analysis/syncasync"

# BOX selects which box's recorded IP to read. Two boxes are live at once (the
# four-arm run still going, the five-arm one being prepared) and they used to
# share one hard-coded path, so a sync aimed at the new box had no way to be
# aimed at the old one. See provision.sh.
#
#   BOX=study_box5  ./sync_to_box.sh
#
BOX="${BOX:-study_box}"
IP="$(cat "/tmp/opencode/${BOX}_ip")"
echo "target  BOX=$BOX  ip=$IP"
KEY=~/.ssh/reviewgate_vultr
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=30 -o BatchMode=yes root@$IP"

# /root/study must exist before extracting: the box image does not create it,
# and tar -C into a missing directory fails after the pipe has already started.
$SSH 'mkdir -p /root/study'

# topology.json is machine-specific and MUST NOT be shipped: it is the box's
# CPU sibling map, captured by prepare_box.py while that box was fully online.
# Copying the dev machine's map over it makes the box record 14 cpus and no SMT
# siblings, and assert_disjoint() then passes for the WRONG reason -- it can no
# longer tell a real 4x2 layout from a laptop. Excluded; prepare_box.py
# re-captures it on the box.
tar czf - \
  --exclude='results/cells' \
  --exclude='results/smoke' \
  --exclude='results/main' \
  --exclude='results/topology.json' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  -C "$SRC" . | $SSH 'tar xzf - -C /root/study'

# the read-only db is rebuilt on the box by build_db.py, not shipped as a binary;
# build_db verifies the rebuilt file matches the hash in the pre-registration.
$SSH 'chmod 0644 /root/study/results/reviewgate_ro.db 2>/dev/null || true'

$SSH 'set -e
export PATH="$HOME/.local/bin:$PATH"
cd /root/study
# --allow-existing: uv venv recreates the venv and drops the console scripts on
# every run, which broke the venv on a repeat sync. The venv is disposable; the
# pinned package versions below are what make it reproducible.
uv venv --allow-existing --python 3.12 .venv >/dev/null 2>&1
uv pip install --python .venv/bin/python -q \
  "fastapi==0.141.1" "starlette==1.6.0" "pydantic==2.13.2" "uvicorn==0.52.4" \
  "aiosqlite==0.22.1" "dependency-injector==4.49.1" "dishka==1.10.1" "httpx" 2>&1 | tail -2
echo "  python: $(.venv/bin/python -V)"
echo "  k6:     $(k6 version | head -1)"
.venv/bin/python -c "
import fastapi, starlette, pydantic, uvicorn, aiosqlite, dependency_injector, dishka
import importlib.metadata as m
print(\"  fastapi\", fastapi.__version__, \"| starlette\", starlette.__version__,
      \"| pydantic\", pydantic.__version__, \"| aiosqlite\", aiosqlite.__version__)
print(\"  dependency-injector\", m.version(\"dependency-injector\"),
      \"| dishka\", m.version(\"dishka\"))
"
'
