#!/bin/sh
# EP069 census world: Haiku 5.5 x3, Sonnet 5.5 x1, 6 questions x explore/search/map (full schema = ~1.2M tokens, over the context window)
PY=../../.venv/bin/python
A=explore,search,map
WORLD=census OUT=census_haiku.jsonl BUDGET=2.0 $PY run.py claude-haiku-5-5 $A 3 > census_haiku.log 2>&1 &
WORLD=census OUT=census_sonnet.jsonl BUDGET=2.5 THREADS=5 $PY run.py claude-sonnet-5-5 $A 1 > census_sonnet.log 2>&1
wait
echo SWEEPDONE
