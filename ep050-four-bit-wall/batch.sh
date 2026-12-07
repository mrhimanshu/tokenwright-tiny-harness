#!/bin/sh
# usage: batch.sh LEVEL [LEVEL...]   e.g. batch.sh Q8_0 Q4_K_M Q3_K_M Q2_K ; env REPS="1 2 3" TASKS="t2_slug t3_page t4_cli t5_rename" SKIP_ST=1
cd "$(dirname "$0")"
PY=../../.venv/bin/python
REPS=${REPS:-"1 2 3"}; TASKS=${TASKS:-"t2_slug t3_page t4_cli t5_rename"}
for L in "$@"; do
  ./start_server.sh models/Qwen3-4B-$L.gguf > server_$L.log 2>&1 &
  SP=$!
  until curl -s 127.0.0.1:8090/health | grep -q ok; do sleep 2; done
  echo "== $L server up $(date -u +%T)"
  [ -z "$SKIP_ST" ] && TW_MODEL=$L $PY single_turn.py
  for r in $REPS; do for t in $TASKS; do TW_MODEL=$L $PY run_agent.py $t $r --cap-min 20; done; done
  kill $SP; wait $SP 2>/dev/null
  echo "== $L done $(date -u +%T)"
done
echo BATCHDONE
