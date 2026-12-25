#!/bin/sh
cd "$(dirname "$0")"
QS=$(python3 -c "import json;print(' '.join(x['id'] for x in json.load(open('questions.json'))))")
for r in 1 2 3; do for a in solo_h55 solo_s55 solo_o55 fleet fleet_v; do for q in $QS; do echo "$a $q $r"; done; done; done | shuf > jobs.txt
xargs -P 6 -L 1 sh -c '../../.venv/bin/python agent.py $0 $1 $2' < jobs.txt > sweep.log 2>&1
echo SWEEP_DONE >> sweep.log
