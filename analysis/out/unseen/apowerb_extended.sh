#!/bin/bash
set -u
cd "/home/zain_khan/Documents/Fall'26/research_fastapi"
U=analysis/out/unseen
LOG=/home/zain_khan/Documents/fastapi/unseen/logs
rm -f analysis/out/unseen/results/D2_g2/apowerb__apowerb.json
UNSEEN_INSTALL_TIMEOUT=7200 python3 $U/attempt.py apowerb__apowerb D2_g2 > $LOG/apowerb_extended.log 2>&1
python3 - <<'PY'
import json
p='analysis/out/unseen/results/D2_g2/progress.json'
d=json.load(open(p))
if 'apowerb__apowerb' not in d['attempted']:
    d['attempted'].append('apowerb__apowerb')
json.dump(d,open(p,'w'),indent=1)
print('apowerb added to attempted')
PY
python3 $U/driver.py D2_g2 $U/d2_candidates.json g2 3 $U/d2_exclude_g2.json > $LOG/D2_g2_resume.log 2>&1
touch /tmp/d2_g2.done
echo done
