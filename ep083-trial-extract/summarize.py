import json, collections
R = [json.loads(l) for l in open("results.jsonl")]
LV = [("clean","report","none","all","L0 clean text"),("pdf","report","none","all","L1 PDF-style"),("pdf","review","none","all","L2 + review wording"),
      ("derived","review","none","all","L3 + derived stats"),("long","review","none","all","L4 + long report"),("long","review","none","pairs","L4 asked 2 at a time"),
      ("long","review","compute","all","L4 + convert hint"),("long","review","nosys","all","L4 no report-only line")]
M = ["claude-haiku-5-5","claude-sonnet-5-6","claude-opus-5-6"]
S = {}
lines = []
for f,n,h,b,lab in LV:
    for m in M:
        rs = [r for r in R if (r["fmt"],r["names"],r["hint"],r["batch"],r["model"])==(f,n,h,b,m)]
        if not rs: continue
        nv = sum(r["n_values"] for r in rs); c = sum(r["n_correct"] for r in rs); mi = sum(r["n_missing"] for r in rs); w = sum(r["n_wrong"] for r in rs)
        fab = sum(r["fabricated_nr"] for r in rs); q = sum(r["quotes_found"] for r in rs); qg = sum(r["quotes_given"] for r in rs)
        cost = sum(r["cost"] for r in rs); ip = sum(r["items_perfect"] for r in rs); ir = sum(r["items_reported"] for r in rs)
        kinds = collections.Counter(k for r in rs for k in r["wrong_kinds"].items())
        S[f"{lab}|{m}"] = dict(n=len(rs), values=nv, correct=c, missing=mi, wrong=w, sens=round(100*c/nv,1), miss_pct=round(100*mi/nv,1), wrong_pct=round(100*w/nv,1),
                             items_perfect=ip, items=ir, fabricated_nr=fab, quotes=f"{q}/{qg}", cost=round(cost,3), cost_per_report=round(cost/len(rs),4),
                             wrong_items=dict(collections.Counter(k for r in rs for k in r["wrong_kinds"]).most_common()), wrong_kinds=dict(collections.Counter(v for r in rs for v in r["wrong_kinds"].values())))
        lines.append(f"{lab:24s} {m:18s} n={len(rs):2d} sens {100*c/nv:5.1f}%  missing {100*mi/nv:5.1f}%  wrong {100*w/nv:4.1f}%  items {ip}/{ir}  fabNR {fab}  quotes {q}/{qg}  ${cost:.3f}  wrongitems {S[f'{lab}|{m}']['wrong_items']} {S[f'{lab}|{m}']['wrong_kinds']}")
# per-item missing at L3/L4 for haiku
for lab_key in ["derived","long"]:
    for m in M:
        rs=[r for r in R if r["fmt"]==lab_key and r["hint"]=="none" and r["batch"]=="all" and r["model"]==m]
        cnt=collections.Counter()
        for r in rs:
            for k,v in r["items"].items():
                if isinstance(v,dict):
                    for kk,vv in v.items():
                        if vv!="ok": cnt[(k,kk.split('.')[1],vv[:5])]+=1
        lines.append(f"  misses {lab_key} {m}: {dict(cnt.most_common(12))}")
lines.append(f"TOTAL runs {len(R)} cost ${sum(r['cost'] for r in R):.2f} calls {sum(r['calls'] for r in R)}")
open("summary.txt","w").write("\n".join(lines)+"\n"); json.dump(S, open("summary.json","w"), indent=1)
print("\n".join(lines))
