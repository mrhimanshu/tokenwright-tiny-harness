#!/bin/sh
cd "$(dirname "$0")"
P=/data/projects/Tokenwright/.venv/bin/python
ARMS=terse,guide,ask,askplus,full
WORKERS=5 $P run.py claude-haiku-5-5 $ARMS 5 > sweep_h.log 2>&1 &
WORKERS=5 $P run.py claude-sonnet-5-6 $ARMS 5 > sweep_s.log 2>&1 &
WORKERS=4 $P run.py claude-opus-5-6 $ARMS 3 > sweep_o.log 2>&1 &
wait
echo SWEEPDONE
