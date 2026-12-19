#!/bin/sh
cd "$(dirname "$0")"
PY=../../.venv/bin/python
THREADS=6 BUDGET=1.0 $PY run.py claude-haiku-5-5 clean,none,vague,stale,bloat 5 > haiku.log 2>&1
THREADS=4 BUDGET=2.4 $PY run.py claude-sonnet-5-5 clean,none,vague,stale,bloat 2 > sonnet.log 2>&1
echo SWEEPDONE >> sonnet.log
