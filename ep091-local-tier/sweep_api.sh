#!/bin/sh
# usage: sweep_api.sh <arm> <threads>
cd "$(dirname "$0")"
xargs -P $2 -L 1 sh -c '../../.venv/bin/python run.py '$1' $0 $1' < jobs.txt
echo SWEEPDONE_$1
