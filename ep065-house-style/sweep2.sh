while kill -0 81902 2>/dev/null; do sleep 10; done
PY=/data/projects/Tokenwright/.venv/bin/python
$PY run.py claude-haiku-5-5 plain,told,rules 4 f6_paste > haiku2.log 2>&1
THREADS=4 BUDGET=1 $PY run.py claude-sonnet-5-5 plain,told,rules 3 f6_paste > sonnet2.log 2>&1
THREADS=3 BUDGET=2 $PY run.py claude-opus-5-5 plain,told,rules 3 f6_paste,f4_freeze,f5_loan > opus2.log 2>&1
echo SWEEP2DONE
