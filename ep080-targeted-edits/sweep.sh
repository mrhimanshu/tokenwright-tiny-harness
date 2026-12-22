#!/bin/sh
cd "$(dirname "$0")"
shuf --random-source=jobs.txt jobs.txt | xargs -P 6 -L 1 ../../.venv/bin/python run.py >> logs/sweep.log 2>&1
echo SWEEPDONE >> logs/sweep.log
