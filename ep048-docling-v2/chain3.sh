#!/bin/sh
cd "$(dirname "$0")"
until grep -q CHAINDONE run_all.log; do sleep 10; done
P2="pages/hand1.png pages/hand2.png pages/hand3.png pages/hardtable2.png"
ROUTE=none THREADS=3 nice -n 10 ../.venv-lab/bin/python run_docling.py d2b results/d2b.jsonl $P2
THREADS=3 nice -n 10 ../.venv-lab/bin/python run_docling.py d500m results/d500m.jsonl pages/ctrlsmall2.png
echo CHAIN3DONE
