import json, statistics as st
from collections import defaultdict
R=[json.loads(l) for l in open('results.jsonl')]
EX=json.load(open('expect.json'))
TEXTP={'fs','fw','col','lh'}
CARD={'pricing':'Team','signin':'Welcome back','usage':'Usage this week'}
g=defaultdict(lambda: defaultdict(list))
for r in R:
    wrong=[w.split(': ',1)[0] for w in r['wrong'] if not ('.fw: 500 ->' in w or w.endswith('.fw: 400 -> 500'))]  # Inter 500 renders as 400 here (no Medium face): invisible, so not counted
    n_text=len(EX[r['design']])*4
    bad_text=sum(1 for w in wrong if w.rsplit('.',1)[1] in TEXTP and not w.startswith('you@company.com.col'))
    card=[w for w in wrong if w.startswith(CARD[r['design']]+'.') and w.rsplit('.',1)[1] in {'rad','pad','bord','bg'}]
    k=('pooled',r['arm']); k2=(r['model'],r['arm'])
    for kk in (k,k2):
        g[kk]['text_ok'].append(100*(1-bad_text/n_text)); g[kk]['card_ok'].append(len(card)==0); g[kk]['bad_text'].append(bad_text)
        g[kk]['pix'].append(r['pixel_off']); g[kk]['pix0'].append(r['pixel_off']<0.05)
out={}
for k,v in sorted(g.items()):
    out['|'.join(k)]=dict(n=len(v['pix']),text_values_ok_pct=round(st.mean(v['text_ok']),1),runs_all_text_right=sum(x==0 for x in v['bad_text']),
        card_box_right=f"{sum(v['card_ok'])}/{len(v['card_ok'])}",pixel_off_median=round(st.median(v['pix']),2),pixel_off_mean=round(st.mean(v['pix']),2),pixel_exact=f"{sum(v['pix0'])}/{len(v['pix0'])}")
    print(k,out['|'.join(k)])
json.dump(out,open('summary.json','w'),indent=1)
