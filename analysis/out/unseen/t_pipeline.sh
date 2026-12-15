#!/bin/bash
# Batch T under the 2026-12-07 amendment: 8 successes per fixed star band.
set -u
cd "/home/zain_khan/Documents/Fall'26/research_fastapi"
U=analysis/out/unseen
LOG=/home/zain_khan/Documents/fastapi/unseen/logs

while [ ! -f /tmp/d2_done_waiting_T ]; do sleep 20; done

python3 $U/make_t_bands.py > $LOG/t_bands.log 2>&1
python3 $U/driver.py T_B0 $U/batch_T_order.json B0 8 > $LOG/T_B0.log 2>&1 &
P1=$!
python3 $U/driver.py T_B1_9 $U/batch_T_order.json B1_9 8 > $LOG/T_B1_9.log 2>&1 &
P2=$!
python3 $U/driver.py T_B10 $U/batch_T_order.json B10 8 > $LOG/T_B10.log 2>&1 &
P3=$!
wait $P1 $P2 $P3

python3 $U/report.py > $LOG/report.log 2>&1
touch /tmp/unseen_all_done
echo "T complete"
