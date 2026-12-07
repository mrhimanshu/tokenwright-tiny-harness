#!/bin/sh
cd "$(dirname "$0")"; PY=../../.venv/bin/python
for L in ${LEVELS:-Q8_0 Q2_K Q4_K_M Q3_K_M}; do
  ./start_server.sh models/Qwen3-4B-$L.gguf > server_gen_$L.log 2>&1 &
  SP=$!
  until curl -s 127.0.0.1:8090/health | grep -q ok; do sleep 2; done
  TW_MODEL=$L $PY gen_demo.py
  kill $SP; wait $SP 2>/dev/null
done
echo GENDONE $(date -u +%T)
