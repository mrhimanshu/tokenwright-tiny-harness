#!/bin/sh
# EP068 sweep 2: the 40-issue "big" inbox. Haiku now; Sonnet + Opus after sweep.sh finishes.
PY=../../.venv/bin/python
OUT=results_haiku_big.jsonl THREADS=4 $PY run.py claude-haiku-5-5 vague-big,rule-big 5 > haiku_big.log 2>&1
while ! grep -q SWEEPDONE sweep.log; do sleep 15; done
OUT=results_sonnet_big.jsonl BUDGET=1.5 THREADS=5 $PY run.py claude-sonnet-5-5 vague-big,rule-big 3 > sonnet_big.log 2>&1 &
OUT=results_opus_big.jsonl BUDGET=1.5 THREADS=4 $PY run.py claude-opus-5-5 vague-big,rule-big 2 > opus_big.log 2>&1
wait
echo SWEEP2DONE
