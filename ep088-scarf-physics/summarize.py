import json, collections, statistics as st
R = [json.loads(l) for l in open("results.jsonl")]
g = collections.defaultdict(list)
for r in R: g[(r["task"], r["arm"], r["model"][7:])].append(r)
out = []
for k in sorted(g):
    rs = sorted(g[k], key=lambda r: r["rep"])
    line = f"{k[0]:8s} {k[1]:6s} {k[2]:10s} n={len(rs)} solved={sum(r['solved'] for r in rs)} checks={sum(r['passed'] for r in rs)}/{sum(r['total'] for r in rs)} cost=${sum(r['cost'] for r in rs):.3f} med_out={st.median(r['out_tok'] for r in rs):.0f}"
    out.append(line)
    for r in rs:
        M = r.get("metrics", {}); keys = [x for x in M if any(s in x for s in ("stretch", "secs", "bottom_z", "drift", "err", "rest", "min_y", "speed", "mean_x"))]
        out.append(f"    r{r['rep']} {r['passed']}/{r['total']} fails={r['fails']} stop={r['stop']} " + " ".join(f"{x}={M[x]}" for x in keys))
print("\n".join(out)); print("total cost $%.2f, runs %d" % (sum(r["cost"] for r in R), len(R)))
open("summary.txt", "w").write("\n".join(out))
