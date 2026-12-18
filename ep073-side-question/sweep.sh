#!/bin/sh
cd "$(dirname "$0")"
PY=../../.venv/bin/python
THREADS=6 BUDGET=1.5 $PY run.py claude-haiku-5-5 base,inline,side,steer 6 > haiku.log 2>&1
THREADS=4 BUDGET=2.4 $PY run.py claude-sonnet-5-5 base,inline,side,steer 2 > sonnet.log 2>&1
echo SWEEPDONE >> sonnet.log
