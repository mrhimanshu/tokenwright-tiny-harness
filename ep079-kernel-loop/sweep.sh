#!/bin/sh
cd "$(dirname "$0")"
for m in claude-haiku-5-5 claude-sonnet-5-5 claude-opus-5-5; do for s in 0 1 2; do
  ../../.venv/bin/python run_loop.py $m $s 6 > logs/${m}_s$s.log 2>&1 &
done; done
wait; echo SWEEPDONE
