#!/usr/bin/env bash
# destroy_instance.sh — DELETE the Vultr study instance. Run LOCALLY.
#
# WHY THIS FILE EXISTS. Nothing in the repository ever destroyed an instance.
# provision.sh creates or reuses; both previous study boxes were torn down by
# hand after evidence extraction. An orphaned dedicated-CPU instance bills at
# ~$0.219/h forever, so "destroy it when finished" being a manual step is an
# open-ended cost leak rather than a convenience issue.
#
# It reads the id recorded by provision.sh, so there is never a hand-typed
# instance id and no chance of deleting the wrong box. Run LOCALLY because this
# is what holds VULTR_API_KEY; the study box itself never needs the credential.
#
# Run:  ./destroy_instance.sh            # destroy the recorded instance
#       ./destroy_instance.sh --list     # show it, delete nothing
#       ./destroy_instance.sh <id>       # destroy a specific id
set -euo pipefail
cd "$(dirname "$0")/../.."
set -a; . ./.env; set +a
: "${VULTR_API_KEY:?VULTR_API_KEY not set in .env}"
AUTH="Authorization: Bearer ${VULTR_API_KEY}"
API="https://api.vultr.com/v2"
BOX="${BOX:-study_box}"
REC="/tmp/opencode/${BOX}.json"
IP_FILE="/tmp/opencode/${BOX}_ip"

[ -f "$REC" ] || {
  echo "FATAL: $REC not found; run provision.sh first (BOX=$BOX)"; exit 1; }

say() { printf '\n=== %s ===\n' "$1"; }
say "all recorded study boxes (deleting only BOX=$BOX)"
python3 - <<'PY'
import glob, json, os
found = False
for f in sorted(glob.glob("/tmp/opencode/study_box*.json")):
    try:
        d = json.load(open(f))
    except Exception as exc:  # noqa: BLE001
        print(f"  {os.path.basename(f):<26} UNREADABLE: {exc}")
        continue
    found = True
    print(f"  {d.get('box', '?'):<14} {d['label']:<28} {d['id']}  {d['ip']}")
if not found:
    print("  (none)")
PY
ID="${1:-$(python3 -c "import json;print(json.load(open('$REC'))['id'])")}"

info="$(curl -sS --max-time 30 -H "$AUTH" "$API/instances/$ID")"
echo "$info" | python3 -c "
import json,sys
d=json.load(sys.stdin)
if 'errors' in d: print('ERROR:', d['errors']); raise SystemExit(1)
i=d['instance']
print(f\"  id      {i['id']}\")
print(f\"  label   {i['label']}\")
print(f\"  plan    {i['plan']}\")
print(f\"  region  {i['region']}\")
print(f\"  status  {i['status']}\")
"

if [ "${1:-}" = "--list" ]; then exit 0; fi

echo
echo "Pull the results BEFORE this. To copy them off the box first:"
echo "  ssh -i ~/.ssh/reviewgate_vultr root@\$(cat $IP_FILE) \\"
echo "    'tar czf - -C /root/study results' | tar xzf - -C $PWD/analysis/syncasync/"
echo
echo "This deletes BOX=$BOX only. The other box's record and IP file are untouched."
echo
printf 'Type DESTROY to delete instance %s permanently: ' "$ID"
read -r answer
[ "$answer" = "DESTROY" ] || { echo "aborted"; exit 1; }

curl -sS --max-time 30 -X DELETE -H "$AUTH" "$API/instances/$ID" | python3 -c "
import json,sys
d=json.load(sys.stdin)
print('  DELETE ->', d if 'errors' in d else 'accepted')
"
rm -f "$REC" "$IP_FILE"
echo "instance $ID destroyed; local handoff files for BOX=$BOX cleared"