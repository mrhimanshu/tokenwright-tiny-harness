import json,collections,sys
R=[json.loads(l) for l in open(sys.argv[1] if len(sys.argv)>1 else 'results.jsonl')]
d=collections.defaultdict(list)
for r in R: d[(r['model'][7:],r['arm'],r['split'],r['task'])].append(r)
for k,v in sorted(d.items()): print(k,sum(x['ok'] for x in v),'/',len(v),'load',sum(x['loaded'] for x in v),[x['answer'] for x in v],v[0]['expected'])
g=collections.defaultdict(list)
for r in R: g[(r['model'][7:],r['arm'],r['split'])].append(r)
for k,v in sorted(g.items()): print(k, f"{sum(x['ok'] for x in v)}/{len(v)} load {sum(x['loaded'] for x in v)} cost ${sum(x['cost'] for x in v):.3f} turns {sum(x['turns'] for x in v)/len(v):.1f}")
print('snoop',sum(r.get('snoop',0) for r in R),'total cost',round(sum(r['cost'] for r in R),3))
