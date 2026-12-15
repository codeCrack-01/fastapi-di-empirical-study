#!/bin/bash
set -u
cd "/home/zain_khan/Documents/Fall'26/research_fastapi"
U=analysis/out/unseen
LOG=/home/zain_khan/Documents/fastapi/unseen/logs

# 1. wait for D2 g2
while [ ! -f /tmp/d2_g2.done ]; do sleep 20; done

# 2. D2 g3, excluding g1 and g2 picks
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
python3 $U/driver.py D2_g3 $U/d2_candidates.json g3 3 $U/d2_exclude_g3.json > $LOG/D2_g3.log 2>&1

# 3. freeze batch T order, then run four strata in parallel
python3 $U/make_t_order.py > $LOG/t_order.log 2>&1
python3 $U/driver.py T_S1 $U/batch_T_order.json S1 6 > $LOG/T_S1.log 2>&1 &
P1=$!
python3 $U/driver.py T_S2 $U/batch_T_order.json S2 6 > $LOG/T_S2.log 2>&1 &
P2=$!
python3 $U/driver.py T_S3 $U/batch_T_order.json S3 6 > $LOG/T_S3.log 2>&1 &
P3=$!
python3 $U/driver.py T_S4 $U/batch_T_order.json S4 6 > $LOG/T_S4.log 2>&1 &
P4=$!
wait $P1 $P2 $P3 $P4

python3 $U/report.py > $LOG/report.log 2>&1
touch /tmp/unseen_pipeline.done
echo done
