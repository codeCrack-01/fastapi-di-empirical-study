#!/bin/bash
# D2 only. Stops before any T stratum and waits for the user.
set -u
cd "/home/zain_khan/Documents/Fall'26/research_fastapi"
U=analysis/out/unseen
LOG=/home/zain_khan/Documents/fastapi/unseen/logs

while [ ! -f /tmp/d2_g2.done ]; do sleep 20; done

python3 - <<'PY'
import json
succ=[]
for c in ('D2_g1','D2_g2'):
    p=f'analysis/out/unseen/results/{c}/progress.json'
    try: succ += json.load(open(p)).get('successes',[])
    except Exception: pass
open('analysis/out/unseen/d2_exclude_g3.json','w').write(json.dumps(sorted(set(succ))))
print('g3 excludes', len(set(succ)))
PY
python3 $U/driver.py D2_g3 $U/d2_g3_nested.json g3 3 $U/d2_exclude_g3.json > $LOG/D2_g3.log 2>&1

touch /tmp/d2_done_waiting_T
echo "D2 complete; T not started"
