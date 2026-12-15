#!/bin/sh
# EP067 sweep: Haiku and Sonnet in parallel (separate files), then Opus. Smoke runs stay in smoke.jsonl.
PY=../../.venv/bin/python
OUT=results_haiku.jsonl $PY run.py claude-haiku-5-5 default,serial,prompted,split 3 > haiku.log 2>&1 &
OUT=results_sonnet.jsonl BUDGET=2.0 $PY run.py claude-sonnet-5-5 default,serial,prompted,split 2 > sonnet.log 2>&1
wait
OUT=results_opus.jsonl BUDGET=1.6 THREADS=4 $PY run.py claude-opus-5-5 default,serial,prompted 2 > opus.log 2>&1
echo SWEEPDONE
