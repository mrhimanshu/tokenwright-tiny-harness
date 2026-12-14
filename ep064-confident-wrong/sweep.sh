PY=../../.venv/bin/python
THREADS=20 $PY run.py claude-haiku-5-5 plain,idk 3 300
THREADS=12 BUDGET=2.6 $PY run.py claude-sonnet-5-5 plain,idk 1 300
THREADS=12 BUDGET=1.6 $PY run.py claude-opus-5-5 plain,idk 1 200
echo SWEEPDONE
