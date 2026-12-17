#!/bin/sh
PY=../../.venv/bin/python
OUT=results_haiku.jsonl BUDGET=1.5 THREADS=6 $PY run.py claude-haiku-5-5 5 > haiku.log 2>&1 &
OUT=results_sonnet.jsonl BUDGET=2.5 THREADS=4 $PY run.py claude-sonnet-5-5 3 > sonnet.log 2>&1
OUT=results_opus.jsonl BUDGET=1.5 THREADS=4 $PY run.py claude-opus-5-5 2 > opus.log 2>&1
wait
echo SWEEPDONE
