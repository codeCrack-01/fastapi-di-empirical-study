#!/usr/bin/env bash
# provision.sh — create the 8-vCPU study box, wait for SSH, verify the pinning.
#
# Idempotent: with --reuse, attaches to an existing instance with the matching
# label instead of creating a new one, so a re-run after a transient failure does
# not leave you paying for two boxes.
#
# The API key is read from .env and must be sent with a "Bearer " prefix. A bare
# token returns 401 "Invalid API token" even when the key is perfectly valid,
# which is indistinguishable from a bad key unless you know the difference.

set -euo pipefail
cd "$(dirname "$0")/../.."

PLAN="${PLAN:-voc-c-8c-16gb-150s-amd}"
REGION="${REGION:-ord}"
OS_ID="${OS_ID:-1743}"          # Ubuntu 22.04 LTS x64
SSH_KEY_ID="${SSH_KEY_ID:-0f496c82-295e-4895-9743-44975722e055}"
LABEL="${LABEL:-syncasync-r40-dedicated}"
REUSE=0
[ "${1:-}" = "--reuse" ] && REUSE=1

# BOX names this run's local handoff files: /tmp/opencode/$BOX_ip and
# /tmp/opencode/$BOX.json. Two study boxes now exist at once -- the four-arm run
# still executing and the five-arm one being prepared -- and the old single
# pair of paths meant provisioning the second box OVERWROTE the first box's
# record. Nothing about that perturbs a measurement, but it made the running
# box un-destroyable by script (destroy_instance.sh would have read the new id)
# and left it billing at ~$0.219/h. One file pair per box is the fix.
#
# BOX=study_box is the original default, so the existing four-arm box keeps its
# current files untouched and the new one uses BOX=study_box5.
BOX="${BOX:-study_box}"
IP_FILE="/tmp/opencode/${BOX}_ip"
REC="/tmp/opencode/${BOX}.json"

set -a; . ./.env; set +a
: "${VULTR_API_KEY:?VULTR_API_KEY not set in .env}"
AUTH="Authorization: Bearer ${VULTR_API_KEY}"
API="https://api.vultr.com/v2"

say() { printf '\n=== %s ===\n' "$1"; }

existing() {
  curl -sS --max-time 30 -H "$AUTH" "$API/instances?per_page=100" \
    | python3 -c "
import json,sys
for i in json.load(sys.stdin).get('instances',[]):
    if i['label'] == '$LABEL' and i['status'] == 'active':
        print(i['id']); break
"
}

say "plan: $PLAN ($REGION)"
if [ "$REUSE" = "1" ]; then
  say "looking for an existing instance labelled $LABEL"
  ID="$(existing || true)"
  if [ -n "${ID:-}" ]; then
    echo "reusing $ID"
  else
    echo "none found; creating"
    ID=""
  fi
fi

if [ -z "${ID:-}" ]; then
  say "creating"
  RESP="$(curl -sS --max-time 60 -X POST -H "$AUTH" -H "Content-Type: application/json" \
    -d "{\"region\":\"$REGION\",\"plan\":\"$PLAN\",\"os_id\":$OS_ID,\"sshkey_id\":[\"$SSH_KEY_ID\"],\"label\":\"$LABEL\"}" \
    "$API/instances")"
  echo "$RESP" | python3 -c "
import json,sys
d=json.load(sys.stdin)
if 'error' in d: print('ERROR:', d); sys.exit(1)
i=d['instance']
print(f\"  id={i['id']} status={i['status']} ip={i.get('main_ip','-')}\")
" || { echo "$RESP"; exit 1; }
  ID="$(echo "$RESP" | python3 -c "import json,sys; print(json.load(sys.stdin)['instance']['id'])")"
fi

say "waiting for status=active and an IP"
IP=""
for i in $(seq 1 60); do
  sleep 10
  R="$(curl -sS --max-time 30 -H "$AUTH" "$API/instances/$ID")"
  read -r ST IP <<<"$(echo "$R" | python3 -c "
import json,sys
i=json.load(sys.stdin)['instance']
print(i['status'], i.get('main_ip') or '')
")"
  echo "  [$i] status=$ST ip=${IP:--}"
  if [ "$ST" = "active" ] && [ -n "$IP" ]; then break; fi
  if [ "$ST" = "failed" ]; then echo "provisioning FAILED"; exit 1; fi
done

[ -n "$IP" ] || { echo "timed out waiting for an IP"; exit 1; }

say "instance"
curl -sS --max-time 30 -H "$AUTH" "$API/instances/$ID" | python3 -c "
import json,sys
i=json.load(sys.stdin)['instance']
print(f\"  id       {i['id']}\")
print(f\"  label    {i['label']}\")
print(f\"  plan     {i['plan']}\")
print(f\"  os       {i['os']}\")
print(f\"  region   {i['region']}\")
print(f\"  main_ip  {i['main_ip']}\")
"

printf '%s\n' "$IP" > "$IP_FILE"
# Record id+ip together so teardown never has to be reconstructed by hand.
# An orphaned dedicated-CPU box bills ~$0.219/h indefinitely; this file is what
# destroy_instance.sh reads, so "destroy it afterwards" is mechanical.
python3 - "$ID" "$IP" "$LABEL" "$PLAN" "$BOX" > "$REC" <<'PY'
import json, sys
json.dump({"id": sys.argv[1], "ip": sys.argv[2], "label": sys.argv[3],
           "plan": sys.argv[4], "box": sys.argv[5]}, sys.stdout)
PY

# Report the other boxes' records, so a second concurrent run is visible rather
# than something you discover at teardown.
say "local handoff files"
ls -1 /tmp/opencode/study_box*.json 2>/dev/null | while read -r f; do
  python3 -c "
import json,sys
d=json.load(open('$f'))
print(f\"  {d.get('box','?'):<14} {d['label']:<28} {d['id']}  {d['ip']}\")
"
done

say "box is up at $IP"
echo "  ip + id -> $IP_FILE, $REC"
echo "Next: BOX=$BOX bootstrap_box.sh, then BOX=$BOX sync_to_box.sh,"
echo "       then BOX=$BOX prepare_box.py before ANY measurement."
echo "Teardown: BOX=$BOX ./destroy_instance.sh   (after pulling results)"
