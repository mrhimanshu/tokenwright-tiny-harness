#!/bin/sh
# sequential queue: carved and full-depth, seeds 0-2 (paired, alternating)
cd "$(dirname "$0")/model-carving"
for s in 0 1 2; do
  for mode in carved full; do
    out=../runs/s${s}_$mode
    [ -f $out/final_params.pkl ] && continue
    flag=""; [ $mode = carved ] && flag="--carving"
    echo "$(date -u +%T) start s$s $mode"
    ../.venv/bin/python ../train_cpu.py ../configs/tiny_s$s.yaml $flag --out $out > $out.log 2>&1
    echo "$(date -u +%T) done s$s $mode rc=$?"
  done
done
