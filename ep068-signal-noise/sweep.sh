#!/bin/sh
# EP068 sweep: Haiku and Sonnet in parallel (separate files), then Opus.
PY=../../.venv/bin/python
A=vague-loud,vague-flat,rule-loud,rule-flat
OUT=results_haiku.jsonl $PY run.py claude-haiku-5-5 $A 5 > haiku.log 2>&1 &
OUT=results_sonnet.jsonl BUDGET=2.0 THREADS=5 $PY run.py claude-sonnet-5-5 $A 3 > sonnet.log 2>&1
wait
OUT=results_opus.jsonl BUDGET=2.0 THREADS=5 $PY run.py claude-opus-5-5 $A 2 > opus.log 2>&1
echo SWEEPDONE
