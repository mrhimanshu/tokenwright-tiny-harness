import json, statistics as st
from collections import defaultdict, Counter
import sys; sys.path.insert(0,'.')
from analyse import pix
P=[json.loads(l) for l in open('probes.jsonl')]
X={(r['model'],r['design'],r['file'] if 'file' in r else None):r for r in []}
px={ (r['model'],r['design'],r['arm'],r['rep']):r for r in map(json.loads,open('pixels.jsonl'))}
g=defaultdict(list)
for r in P:
    nm,_=pix(f"inputs/{r['design']}/screenshot.png", r['shot_nomq'])
    r['pixel_off_nomq']=round(nm,2); r['pixel_off']=px[(r['model'],r['design'],r['arm'],r['rep'])]['pixel_off_pct']
    r['exact_pct']=round(100*r['values_exact']/r['values_total'],1)
    g[(r['model'],r['arm'])].append(r)
S={}
for (m,a),rs in sorted(g.items()):
    S[f"{m}|{a}"]=dict(n=len(rs),values_exact_mean=round(st.mean(r['exact_pct'] for r in rs),1),values_exact_min=min(r['exact_pct'] for r in rs),
      perfect_runs=sum(r['exact_pct']==100 for r in rs),
      pixel_off_median=round(st.median(r['pixel_off'] for r in rs),2),pixel_off_mean=round(st.mean(r['pixel_off'] for r in rs),2),
      pixel_off_nomq_median=round(st.median(r['pixel_off_nomq'] for r in rs),2),pixel_off_nomq_mean=round(st.mean(r['pixel_off_nomq'] for r in rs),2),
      pixel_exact_runs=sum(r['pixel_off']<0.05 for r in rs),
      wrong_by_prop=dict(Counter(w.split(':')[0].split('.')[-1] for r in rs for w in r['wrong'])))
    print(m,a,S[f"{m}|{a}"])
json.dump(S,open('summary_final.json','w'),indent=1)
with open('results.jsonl','w') as f:
    for r in P: f.write(json.dumps({k:v for k,v in r.items() if k!='shot_nomq'},ensure_ascii=False)+'\n')
