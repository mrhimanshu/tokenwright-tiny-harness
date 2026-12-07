#!/bin/sh
# resumed after restarts (cache-ram 0, then -t 3) at t5_rename rep 1
cd "$(dirname "$0")"
run() { echo "START $1 $2 $(date -u +%T)"; ../../.venv/bin/python run_agent.py $1 $2 --cap-min 60; }
run t5_rename 1
for rep in 2 3; do for t in t2_slug t3_page t4_cli t5_rename; do run $t $rep; done; done
echo BATCHDONE
