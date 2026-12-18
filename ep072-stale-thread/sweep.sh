#!/bin/sh
# EP072 sweep: all arms chained in ONE script (Lessons 11/15 Dec)
cd "$(dirname "$0")"
PY=../../.venv/bin/python
export OUT=results.jsonl
THREADS=8 BUDGET=1.0 $PY run.py claude-haiku-5-5 clean 40 0-19
THREADS=8 BUDGET=1.0 $PY run.py claude-haiku-5-5 full 40 0-19
THREADS=8 BUDGET=1.0 $PY run.py claude-haiku-5-5 clean 12 0-19
THREADS=8 BUDGET=1.0 $PY run.py claude-haiku-5-5 full 12 0-19
THREADS=6 BUDGET=0.9 $PY run.py claude-sonnet-5-5 clean 40 0-19
THREADS=6 BUDGET=1.6 $PY run.py claude-opus-5-5 clean 40 0-19
THREADS=4 BUDGET=1.2 $PY run.py claude-fable-5-2 clean 40 0-9
THREADS=4 BUDGET=1.0 $PY run.py claude-sonnet-5-5 full 40 0-3
THREADS=3 BUDGET=1.5 $PY run.py claude-opus-5-5 full 40 0-2
echo SWEEPDONE
