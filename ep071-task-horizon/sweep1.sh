#!/bin/sh
cd "$(dirname "$0")"; PY=../../.venv/bin/python
OUT=results.jsonl BUDGET=0.6 $PY run.py claude-haiku-5-5 blind 0-7 200 &
OUT=results.jsonl BUDGET=1.6 THREADS=4 $PY run.py claude-sonnet-5-5 blind 0-5 200 &
OUT=results.jsonl BUDGET=1.4 THREADS=3 $PY run.py claude-opus-5-5 blind 0-5 200 &
wait
OUT=results.jsonl BUDGET=1.2 THREADS=3 $PY run.py claude-fable-5-2 blind 0-3 200
echo SWEEP1DONE
