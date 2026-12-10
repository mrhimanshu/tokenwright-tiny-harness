#!/bin/sh
PY=../../.venv/bin/python
$PY energy_lab.py claude_code 1 3
$PY energy_lab.py session 0 3
$PY energy_lab.py tiny_cache 1 3
$PY energy_lab.py tiny_nocache 0 3
echo CHAINDONE
