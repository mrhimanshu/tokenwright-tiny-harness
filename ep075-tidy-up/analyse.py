import json, collections
R = [json.loads(l) for l in open("results.jsonl")]
seen=set(); RR=[]
for r in R:
    k=(r['model'],r['item'],r['arm'],r['rep'])
    if k in seen: continue
    seen.add(k); RR.append(r)
R=RR
M = lambda m: m.split("-")[1]
t = collections.defaultdict(lambda: [0, 0])
for r in R:
    t[(M(r['model']), r['arm'], r['cat'])][0] += r['ok']; t[(M(r['model']), r['arm'], r['cat'])][1] += 1
    t[(M(r['model']), r['arm'], 'ALL')][0] += r['ok']; t[(M(r['model']), r['arm'], 'ALL')][1] += 1
cats = ["corr", "multi", "keep", "ask", "cmd", "hedge", "ALL"]
print("model   arm     " + " ".join(f"{c:>8s}" for c in cats))
for m in ["haiku", "sonnet", "opus"]:
    for a in ["tidy", "guarded"]:
        print(f"{m:7s} {a:7s} " + " ".join(f"{t[(m,a,c)][0]:>3d}/{t[(m,a,c)][1]:<4d}" for c in cats))
print("\nper item failures (model arm: fails/n)")
f = collections.defaultdict(lambda: [0, 0])
for r in R:
    f[(r['item'], M(r['model']), r['arm'])][0] += (not r['ok']); f[(r['item'], M(r['model']), r['arm'])][1] += 1
items = sorted({k[0] for k in f if f[k][0]})
for it in items:
    print(it, "  ".join(f"{m[:2]}-{a[0]} {f[(it,m,a)][0]}/{f[(it,m,a)][1]}" for m in ["haiku","sonnet","opus"] for a in ["tidy","guarded"]))
print("\nchatter (preamble) / bloat counts")
for m in ["haiku","sonnet","opus"]:
    for a in ["tidy","guarded"]:
        rs=[r for r in R if M(r['model'])==m and r['arm']==a]
        print(m,a,"chatter",sum(r['chatter'] for r in rs),"bloat",sum(r['bloat'] for r in rs),"n",len(rs), "out_tok med", sorted(r['out_tok'] for r in rs)[len(rs)//2], "cost $%.3f"%sum(r['cost'] for r in rs))
print("total cost $%.2f"%sum(r['cost'] for r in R), "calls", len(R))

print("\nHARD+EASY combined per model/arm")
for m in ["haiku","sonnet","opus"]:
    for a in ["tidy","guarded"]:
        rs=[r for r in R if M(r['model'])==m and r['arm']==a]
        print(m,a,"ok",sum(r['ok'] for r in rs),"/",len(rs))
print("\nEvery Haiku failure:")
for r in R:
    if not r['ok']:
        kind = "bloat" if r['bloat'] else ("bad:"+r['bad'][0][:25] if r['bad'] else "miss:"+r['miss'][0][:25])
        print(f"{r['item']:3s} {r['arm']:7s} r{r['rep']} {kind:32s} | {r['output'][:140]!r}")
