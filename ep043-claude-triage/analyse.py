"""Summarise EP043: single-call arms (results.jsonl) + plugin triage runs (plugin_runs/*). Merges into summary.json."""
import json, glob, os, collections
S = {json.loads(l)['fid']: json.loads(l) for l in open('data/sample.jsonl')}
by_test = {p['test']: p for p in S.values()}
summ = json.load(open('summary.json')) if os.path.exists('summary.json') else {}
R = [json.loads(l) for l in open('results.jsonl')]
def conf(rows):
    tp = sum(r['real'] and r['keep'] for r in rows); fn = sum(r['real'] and not r['keep'] for r in rows)
    fp = sum((not r['real']) and r['keep'] for r in rows); tn = sum((not r['real']) and not r['keep'] for r in rows)
    return dict(n=len(rows), real_kept=tp, real_hidden=fn, false_kept=fp, false_removed=tn,
                false_removed_pct=round(100 * tn / max(1, tn + fp), 1), real_hidden_pct=round(100 * fn / max(1, tp + fn), 1))
single = {}
for arm in sorted({r['arm'] for r in R}):
    rows = [r for r in R if r['arm'] == arm]
    c = conf(rows); c['cost_total'] = round(sum(r['cost'] for r in rows), 4)
    c['cost_per_finding'] = round(c['cost_total'] / len(rows), 5); c['sec_median'] = sorted(r['sec'] for r in rows)[len(rows) // 2]
    plug = set(open('data/plugin_set.txt').read().strip().split(','))
    c['on_plugin_set'] = conf([r for r in rows if r['fid'] in plug])
    # majority of 3 per finding
    maj = collections.defaultdict(list)
    for r in rows: maj[r['fid']].append(r['keep'])
    c['majority_of_3'] = conf([dict(real=S[f]['real'], keep=sum(v) >= 2) for f, v in maj.items()])
    c['flip_findings'] = sum(1 for v in maj.values() if 0 < sum(v) < len(v))
    single[arm] = c
summ['single_call'] = single
plugin = {}
for js in sorted(glob.glob('plugin_runs/*.json')):
    name = os.path.basename(js)[:-5]
    d = json.load(open(js)) if os.path.getsize(js) else None
    rep = sorted(glob.glob(f'plugin_runs/{name}_report/FINDINGS-TRIAGE.jsonl'))
    if not d or not rep: continue
    rows = []
    for l in open(rep[0]):
        f = json.loads(l); t = os.path.basename(f['file'])[:-3]; p = by_test[t]
        rows.append(dict(fid=p['fid'], test=t, cat=p['cat'], real=p['real'], keep=f['verdict'] == 'valid', verdict=f['verdict'],
                         votes=[v.get('verdict') for v in f.get('votes', [])]))
    c = conf(rows); c['cost_total'] = round(d['total_cost_usd'], 4); c['cost_per_finding'] = round(d['total_cost_usd'] / len(rows), 4)
    c['minutes'] = round(d['duration_ms'] / 60000, 1); c['rows'] = rows
    plugin[name] = c
summ['plugin'] = plugin
json.dump(summ, open('summary.json', 'w'), indent=1)
for k, v in single.items(): print('single', k, {x: y for x, y in v.items()})
for k, v in plugin.items(): print('plugin', k, {x: y for x, y in v.items() if x != 'rows'}); [print('   ', r) for r in v['rows']]
