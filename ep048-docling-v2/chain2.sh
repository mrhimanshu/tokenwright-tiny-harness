#!/bin/sh
# after the 500M accuracy run: chart second chance, 2B on 12 pages, paired speed test
cd "$(dirname "$0")"
while kill -0 115381 2>/dev/null; do sleep 10; done
echo "D500M_DONE"
THREADS=3 PROMPT="<doclang> [<detailed>]" nice -n 10 ../.venv-lab/bin/python run_docling.py d500m results/chart_detailed_d500m.jsonl pages/chart1.png pages/chart2.png pages/hardchart1.png
P2="pages/hand1.png pages/hand2.png pages/hand3.png pages/hardtable2.png pages/hardtable3.png pages/hardhindi2.png"
THREADS=3 nice -n 10 ../.venv-lab/bin/python run_docling.py d2b results/d2b.jsonl $P2
./speed_pair.sh
echo CHAINDONE
