#!/bin/sh
# usage: sh sweep.sh <model> <targets...>   (3 seeds each, shuffled order, skips done runs)
export ANTHROPIC_API_KEY=$(cat ~/.config/anthropic/key)
M=$1; shift
for job in $(for t in "$@"; do for s in 1 2 3; do echo "$t:$s"; done; done | shuf ); do
  t=${job%:*}; s=${job#*:}
  if [ -f results.jsonl ] && grep -q "\"model\": \"$M\", \"target\": $t, \"seed\": $s, \"mode\": \"${MODE:-easy}\"" results.jsonl; then continue; fi
  ../../.venv/bin/python fill.py run $M $t $s ${MODE:-easy} || echo "FAIL $M $t $s"
done
echo SWEEPDONE $M
