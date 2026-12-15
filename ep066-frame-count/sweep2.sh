PY=../../.venv/bin/python
THREADS=16 $PY run.py claude-haiku-5-5 grid64,grid64L 3
THREADS=10 BUDGET=0.6 $PY run.py claude-sonnet-5-5 grid64 1
echo SWEEP2DONE
