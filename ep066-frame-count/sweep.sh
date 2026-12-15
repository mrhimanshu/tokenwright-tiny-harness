PY=../../.venv/bin/python
ALL=f1,f4,f8,f16,f32,f64,grid16
THREADS=16 $PY run.py claude-haiku-5-5 $ALL 3
echo HAIKUDONE
THREADS=10 BUDGET=3.0 $PY run.py claude-sonnet-5-5 $ALL 1
echo SWEEPDONE
