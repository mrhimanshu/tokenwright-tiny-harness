#!/bin/sh
cd "$(dirname "$0")"; PY=../../.venv/bin/python
while ! grep -q SWEEP1DONE sweep1.log; do sleep 10; done
OUT=results.jsonl BUDGET=0.5 THREADS=4 $PY run.py claude-haiku-5-5 sighted 0-7 200 &
OUT=results.jsonl BUDGET=2.0 THREADS=4 $PY run.py claude-sonnet-5-5 sighted 0-3 200 &
wait
echo SWEEP2DONE
