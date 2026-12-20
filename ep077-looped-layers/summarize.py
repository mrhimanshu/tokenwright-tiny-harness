"""Summarise results.jsonl -> summary.json + printed table (mean, min-max over seeds)."""
import json, statistics as st
from collections import defaultdict
R = [json.loads(l) for l in open("results.jsonl")]
g = defaultdict(list)
for r in R:
    g[(r["task"], r["arch"], r["eval_loops"])].append(r)
out = {}
for k in sorted(g):
    rs = g[k]
    row = {"n": len(rs), "seeds": sorted(r["seed"] for r in rs), "params_body": rs[0]["params_body"],
           "acc": round(100 * st.mean(r["acc"] for r in rs), 1), "acc_min": round(100 * min(r["acc"] for r in rs), 1),
           "acc_max": round(100 * max(r["acc"] for r in rs), 1), "train_s": round(st.mean(r["train_s"] for r in rs), 1),
           "infer_ms_256": round(st.median(r["infer_ms_256"] for r in rs), 2)}
    for h in range(1, 5):
        key = f"acc_h{h}"
        if key in rs[0]:
            row[key] = round(100 * st.mean(r[key] for r in rs), 1)
    out["|".join(map(str, k))] = row
    print(f"{k[0]:5s} {k[1]:7s} L{k[2]} n={row['n']} body={row['params_body']:>7} acc={row['acc']:5.1f} ({row['acc_min']}-{row['acc_max']})"
          f" h3={row.get('acc_h3', '')} h4={row.get('acc_h4', '')} train={row['train_s']}s infer={row['infer_ms_256']}ms")
json.dump(out, open("summary.json", "w"), indent=1)
