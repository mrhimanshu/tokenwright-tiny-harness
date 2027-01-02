#!/bin/sh
# for each task: base repo must fail some hidden tests; base + ref must pass visible + hidden
cd "$(dirname "$0")"
for t in refund discount lowstock cents timezone idem; do
  h=$t; [ $t = timezone ] && h=timezone_
  for mode in base ref; do
    d=$(mktemp -d); cp -r repo/. $d/; [ $mode = ref ] && cp -r ref/$t/. $d/
    cp hidden/$h.py $d/tests/test_hidden.py
    r=$(cd $d && /data/projects/Tokenwright/EP102-ask-or-guess/lab/.venv/bin/python -m pytest -q tests 2>&1 | tail -1)
    echo "$t $mode: $r"; rm -rf $d
  done
done
