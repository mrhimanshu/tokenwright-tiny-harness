#!/bin/sh
cd "$(dirname "$0")"
for rep in 1 2 3; do for t in t2_slug t3_page t4_cli t5_rename; do
  echo "START $t $rep $(date -u +%T)"
  ../../.venv/bin/python run_agent.py $t $rep --cap-min 40
done; done
echo BATCHDONE
