set -x
PY=/data/projects/Tokenwright/.venv/bin/python
$PY run.py claude-haiku-5-5 plain,told,rules 4 > haiku.log 2>&1
THREADS=4 BUDGET=2.6 $PY run.py claude-sonnet-5-5 plain,told,rules 3 > sonnet.log 2>&1
THREADS=3 BUDGET=1.6 $PY run.py claude-opus-5-5 plain 3 > opus.log 2>&1
echo SWEEPDONE
