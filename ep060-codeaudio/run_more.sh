#!/bin/sh
cd /data/projects/Tokenwright/EP060-codeaudio/lab
TASKS=TRANSCRIBE NWRITE=0 /data/projects/Tokenwright/.venv/bin/python run.py sonnet 1 > run_sonnet_tr.log 2>&1
TASKS=HEAR,TRANSCRIBE NWRITE=3 /data/projects/Tokenwright/.venv/bin/python run.py opus 1 > run_opus.log 2>&1
TASKS=TRANSCRIBE NWRITE=0 /data/projects/Tokenwright/.venv/bin/python run.py haiku 1 > run_haiku_tr.log 2>&1
echo MOREDONE > run_more.done
