import json, sys
from collections import Counter, defaultdict
g = json.load(open('grades_haiku.json'))
c = defaultdict(Counter); cw = Counter()
qs = None
if len(sys.argv) > 1:
    qs = {json.loads(l)['qid'] for l in open('data/contexts.jsonl')}
for l in open('results.jsonl'):
    x = json.loads(l)
    if qs is not None and x['qid'] not in qs: continue
    gr = g.get(f"{x['qid']}||{x['answer'].strip().lower()}", '?')
    c[(x['model'], x['arm'])][gr] += 1
    if gr == 'INCORRECT' and (x['conf'] or 0) >= 80: cw[(x['model'], x['arm'])] += 1
for k, v in sorted(c.items()):
    n = sum(v.values())
    print(f"{k[0]:18s} {k[1]:7s} n={n:3d} correct={v['CORRECT']:3d} ({100*v['CORRECT']/n:4.1f}%) wrong={v['INCORRECT']:3d} idk={v['NOT_ATTEMPTED']:3d} ?={v['?']} confwrong={cw[k]}")
