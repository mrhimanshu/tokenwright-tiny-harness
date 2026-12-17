#!/bin/sh
cd "$(dirname "$0")"; PY=../../.venv/bin/python
OUT=results.jsonl BUDGET=0.5 THREADS=4 $PY run.py claude-haiku-5-5 sighted 0-7 200 &
OUT=results.jsonl BUDGET=1.2 THREADS=4 $PY run.py claude-sonnet-5-5 sighted 0-3 200 &
wait
echo SWEEP3DONE
