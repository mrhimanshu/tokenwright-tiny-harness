#!/bin/sh
# EP069 sweep: Haiku 5.5 x3 reps and Sonnet 5.5 x1 rep, all 12 questions x 4 arms (separate files, in parallel)
PY=../../.venv/bin/python
A=explore,full,search,map
OUT=results_haiku.jsonl BUDGET=2.0 $PY run.py claude-haiku-5-5 $A 3 > haiku.log 2>&1 &
OUT=results_sonnet.jsonl BUDGET=4.5 THREADS=5 $PY run.py claude-sonnet-5-5 $A 1 > sonnet.log 2>&1
wait
echo SWEEPDONE
