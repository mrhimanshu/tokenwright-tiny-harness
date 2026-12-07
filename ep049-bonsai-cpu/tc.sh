#!/bin/sh
cd "$(dirname "$0")"
for rep in 1 2 3; do ../../.venv/bin/python think_code.py $rep; done
echo THINKDONE
