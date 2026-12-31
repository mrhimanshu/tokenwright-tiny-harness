#!/bin/sh
cd "$(dirname "$0")"
PY=/data/projects/Tokenwright/.venv/bin/python
for rep in 1 2 3; do
  for c in "claude-haiku-5-5 rewrite" "claude-haiku-5-5 tool" "claude-sonnet-5-6 rewrite" "claude-sonnet-5-6 tool" "claude-opus-5-6 rewrite"; do
    $PY chain.py $c $rep 100 >> sweep.log 2>&1 &
  done
done
wait
echo ALLDONE >> sweep.log
