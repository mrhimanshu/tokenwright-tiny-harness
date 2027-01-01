#!/bin/sh
# EP100 sweep. Haiku: full grid. Sonnet: terse full + detailed n3/n599 (1 rep n599). Opus: terse n3/n60/n599.
PY=../../.venv/bin/python
H=claude-haiku-5-5; S=claude-sonnet-5-6; O=claude-opus-5-6
( for st in terse detailed; do for a in n3 sib5 n60 n200 n599; do for r in 1 2 3; do STYLE=$st $PY run.py $H $a $r; done; done; done ) > sweep_h.log 2>&1 &
( for a in n3 sib5 n60 n200 n599; do for r in 1 2 3; do STYLE=terse $PY run.py $S $a $r; done; done
  for r in 1 2 3; do STYLE=detailed $PY run.py $S n3 $r; done; STYLE=detailed $PY run.py $S n599 1 ) > sweep_s.log 2>&1 &
( for a in n3 n60 n599; do for r in 1 2 3; do STYLE=terse $PY run.py $O $a $r; done; done ) > sweep_o.log 2>&1 &
wait
echo SWEEP_DONE
