#!/bin/sh
cd "$(dirname "$0")"
PY=../../.venv/bin/python
THREADS=2 $PY run.py claude-sonnet-5-5 bloat 2 > sonnet2.log 2>&1
THREADS=3 BUDGET=1.2 $PY run.py claude-opus-5-5 clean,bloat 1 > opus.log 2>&1
echo SWEEPDONE >> opus.log
