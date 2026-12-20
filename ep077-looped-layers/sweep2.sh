#!/bin/sh
# EP077 final sweep (v3). Reasoning: chain mod 7, 1-4 steps, 12000 steps, lr 1e-3. Knowledge: 131,072 facts, 10000 steps x 512.
# Same d=64 models for both. u1/u2/u4 = ONE shared layer run 1/2/4 times; plain4 = 4 separate layers; uR = random 1/2/4 loops in training.
# loop1/loop4 = Inkling-style 3-block (in, middle x loops, out). Seed 0 of u1/u2/u4 hops came from pilot3 (same settings).
cd "$(dirname "$0")"
jobs="hops:plain4:0 hops:uR:0 facts:u1:0 facts:u2:0 facts:u4:0 facts:plain4:0"
for s in 1 2; do
  for a in u1 u2 u4 plain4 uR; do jobs="$jobs hops:$a:$s"; done
  for a in u1 u2 u4 plain4; do jobs="$jobs facts:$a:$s"; done
done
for s in 1 2; do jobs="$jobs hops:loop1:$s hops:loop4:$s"; done
echo $jobs | tr ' ' '\n' | xargs -P 3 -I{} sh -c '
  t=$(echo {} | cut -d: -f1); a=$(echo {} | cut -d: -f2); s=$(echo {} | cut -d: -f3)
  if [ $t = hops ]; then extra="--steps 12000 --lr 1e-3"; else extra="--steps 10000 --bs 512 --n_ent 128 --lr 2e-3"; fi
  KMAX=4 nice -n 10 .venv-lab/bin/python loop.py --task $t --arch $a --seed $s --d 64 $extra --threads 1 --out results.jsonl > logs/$t-$a-$s.log 2>&1
'
echo SWEEPDONE
