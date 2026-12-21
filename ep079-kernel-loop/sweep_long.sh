#!/bin/sh
cd "$(dirname "$0")"
for s in 10 11 12; do ../../.venv/bin/python run_loop.py claude-haiku-5-5 $s 20 > logs/long_haiku_s$s.log 2>&1 & done
wait; echo LONGDONE
