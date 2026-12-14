"""rescore.py: re-run style.py on every saved run folder and update results.jsonl in place (keeps a .bak)."""
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from style import check
p = os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else 'results.jsonl')
shutil.copy(p, p + '.bak')
rows = [json.loads(l) for l in open(p)]
for x in rows:
  d = os.path.join(HERE, 'runs', f"{x['model'].split('-')[1]}-{x['arm']}-{x['task']}-{x['rep']}")
  x.update(check(x['task'], d))
open(p, 'w').write(''.join(json.dumps(x) + '\n' for x in rows))
print(len(rows), 'rescored')
