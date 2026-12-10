#!/bin/sh
P=../../.venv/bin/python
$P agent.py haiku v1 1 19 medium
$P agent.py haiku v2 0 9 medium
$P agent.py sonnet v1 0 9 medium
$P agent.py haiku v1 0 19 medium
echo CHAINDONE
