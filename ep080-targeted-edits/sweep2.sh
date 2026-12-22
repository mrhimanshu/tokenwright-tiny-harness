#!/bin/sh
cd "$(dirname "$0")"
while ! grep -q SWEEPDONE logs/sweep.log; do sleep 20; done
MAXTOK=64000 xargs -P 6 -L 1 ../../.venv/bin/python run.py < jobs2.txt >> logs/sweep2.log 2>&1
echo SWEEPDONE >> logs/sweep2.log
