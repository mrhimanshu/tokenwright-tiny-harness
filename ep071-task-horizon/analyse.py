"""Summarise results.jsonl -> stdout + summary.json"""
import json, sys, collections, os
from world import make_task
F = sys.argv[1] if len(sys.argv) > 1 else "results.jsonl"
R = [json.loads(l) for l in open(F)]
G = collections.defaultdict(list)
for r in R: G[(r["model"].replace("claude-", ""), r["arm"], r["N"], r["effort"])].append(r)
out = {}
for k in sorted(G):
    rs = G[k]; N = k[2]
    fe = [r["first_error"] or N + 1 for r in rs]
    surv = {c: sum(f > c for f in fe) / len(fe) for c in (10, 25, 50, 100, 150, 200) if c <= N}
    srt = sorted(fe); med = srt[len(srt) // 2] if len(srt) % 2 else (srt[len(srt)//2 - 1] + srt[len(srt)//2]) / 2
    loc = [x for r in rs for x in r["local"]]
    kinds = collections.Counter(); kerr = collections.Counter()
    for r in rs:
        for kd, ok in zip(r["kinds"], r["local"]):
            kinds[kd] += 1; kerr[kd] += (not ok)
    trunc = sum(1 for r in rs if "max_tokens" in r.get("stops", []))
    first_kinds = collections.Counter(r["kinds"][r["first_error"] - 1] for r in rs if r["first_error"])
    d = dict(n=len(rs), perfect=sum(r["first_error"] is None for r in rs), first_errors=sorted(fe), median_first_error=med,
             steps_ok_before_first_error=[f - 1 for f in sorted(fe)], survival=surv,
             local_acc=round(sum(loc) / len(loc), 4), local_errors=len(loc) - sum(loc), truncated=trunc,
             first_error_kinds=dict(first_kinds), kind_err={kd: f"{kerr[kd]}/{kinds[kd]}" for kd in kinds},
             cost=round(sum(r["cost"] for r in rs), 3), mean_out_tok=int(sum(r["out_tok"] for r in rs) / len(rs)),
             mean_secs=round(sum(r["secs"] for r in rs) / len(rs), 1))
    out["|".join(map(str, k))] = d
    print(k, f"n={d['n']} perfect={d['perfect']} median_first_err={med} fe={d['first_errors']} local={d['local_acc']:.3f} "
             f"trunc={trunc} cost=${d['cost']} out_tok={d['mean_out_tok']} secs={d['mean_secs']}")
    print("    survival", surv, "| first-error kinds", dict(first_kinds))
print("TOTAL $", round(sum(r["cost"] for r in R), 2), "runs", len(R))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(F)), "summary.json"), "w"), indent=1)
