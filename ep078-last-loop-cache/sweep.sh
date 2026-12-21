#!/bin/sh
# usage: sweep.sh out.jsonl task:arch:seed ...
cd "$(dirname "$0")"; out=$1; shift
echo "$@" | tr ' ' '\n' | xargs -P ${PAR:-3} -I{} sh -c '
  t=$(echo {} | cut -d: -f1); a=$(echo {} | cut -d: -f2); s=$(echo {} | cut -d: -f3)
  nice -n 10 .venv-lab/bin/python lastloop.py --task $t --arch $a --seed $s --steps ${STEPS:-8000} ${EXTRA} --out '"$out"' > logs/${LOGP}$t-$a-$s.log 2>&1
'
echo SWEEPDONE
