#!/bin/sh
cd /data/projects/Tokenwright/EP060-codeaudio/lab
for m in haiku sonnet opus; do
  /data/projects/Tokenwright/.venv/bin/python run.py $m 2 > run_$m.log 2>&1
done
echo ALLDONE > run_all.done
