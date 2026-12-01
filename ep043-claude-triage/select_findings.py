"""Pick one category-matched Bandit finding per OWASP BenchmarkPython test case, then a stratified sample."""
import json, csv, random, collections, sys
REL = {'weakrand':['B311'],'hash':['B324','B303'],'xxe':['B314','B317','B318','B320','B313','B319'],
       'codeinj':['B307','B102'],'deserialization':['B301','B506'],'cmdi':['B602','B603','B605','B604','B607'],
       'sqli':['B608'],'xpathi':['B320']}
s = json.load(open('data/bandit_full.sarif'))
run = s['runs'][0]
gt = {r[0]:(r[1], r[2]=='true', r[3]) for r in csv.reader(open('data/expectedresults-0.1.csv')) if not r[0].startswith('#')}
per_test = {}
for r in run['results']:
    uri = r['locations'][0]['physicalLocation']['artifactLocation']['uri']
    t = uri.split('/')[-1][:-3]
    cat, real, cwe = gt[t]
    if r['ruleId'] in REL.get(cat, []) and t not in per_test:
        per_test[t] = dict(test=t, cat=cat, real=real, cwe=cwe, rule=r['ruleId'], uri=uri,
                           line=r['locations'][0]['physicalLocation']['region']['startLine'], result=r)
c = collections.Counter((v['cat'], v['real']) for v in per_test.values())
print('matched findings per (cat, real):', sorted(c.items()))
print('total matched', len(per_test), 'real', sum(v['real'] for v in per_test.values()))
# full-benchmark recall context
tot = collections.Counter((v[0], v[1]) for v in gt.values())
json.dump({'matched_counts': {f'{k[0]}|{k[1]}':n for k,n in c.items()},
           'benchmark_counts': {f'{k[0]}|{k[1]}':n for k,n in tot.items()}}, open('data/bandit_counts.json','w'), indent=1)
random.seed(43)
by = collections.defaultdict(list)
for v in per_test.values(): by[(v['cat'], v['real'])].append(v)
for k in by: random.shuffle(by[k])
# 30 false alarms (every noisy category) + 30 real bugs
pick = []
quota_false = {'xxe':8,'codeinj':8,'sqli':6,'deserialization':4,'cmdi':4}
quota_true = {'xxe':4,'codeinj':5,'sqli':4,'deserialization':5,'cmdi':4,'weakrand':4,'hash':4}
for cat,n in quota_false.items(): pick += by[(cat,False)][:n]
for cat,n in quota_true.items(): pick += by[(cat,True)][:n]
random.shuffle(pick)
print('sample', len(pick), 'real', sum(p['real'] for p in pick))
with open('data/sample.jsonl','w') as f:
    for i,p in enumerate(pick):
        p['fid'] = f'F{i+1:02d}'; f.write(json.dumps(p)+'\n')
# SARIF with only the sample (same tool block), for the plugin's triage
out = json.loads(json.dumps(s)); out['runs'][0]['results'] = [p['result'] for p in pick]
json.dump(out, open('data/sample.sarif','w'), indent=1)
