#!/bin/sh
# usage: sh sweep.sh jobs.txt   (each line: model kind idx); 3 runs at a time
cd "$(dirname "$0")"
xargs -P 3 -L 1 sh -c '.venv-lab/bin/python hunt.py "$0" "$1" "$2" >> sweep.log 2>&1' < "$1"
echo SWEEPDONE >> sweep.log
