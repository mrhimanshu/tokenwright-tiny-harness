#!/bin/sh
# usage: sweep_local.sh <arm>
cd "$(dirname "$0")"
while read t r; do ../../.venv/bin/python run.py $1 $t $r; done < jobs.txt
echo SWEEPDONE_$1
