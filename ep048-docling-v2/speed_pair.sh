#!/bin/sh
# Paired speed test (EP033 rule): same page, both models back to back, order shuffled per page, same threads.
# Granite Docling V2 500M (bf16) vs Nemotron 3.5 Parse (bf16, EP034 settings). One process per page per model (load time excluded).
cd "$(dirname "$0")"
PAGES="report2 table2 hand2 hindi2 hardreport2 hardtable2"
for p in $PAGES; do
  if [ $(shuf -i 0-1 -n 1) = 0 ]; then ORDER="doc nemo"; else ORDER="nemo doc"; fi
  for m in $ORDER; do
    if [ $m = doc ]; then THREADS=3 nice -n 10 ../.venv-lab/bin/python run_docling.py d500m results/speed_d500m.jsonl pages/$p.png 2>&1 | grep '^\[';
    else THREADS=3 DTYPE=bfloat16 nice -n 10 ../.venv-nemo/bin/python run_nemotron.py parse35 results/speed_parse35.jsonl pages/$p.png 2>&1 | grep '^\['; fi
    echo "ORDER $p $m $(uptime | sed 's/.*average: //')"
  done
done
echo SPEEDDONE
