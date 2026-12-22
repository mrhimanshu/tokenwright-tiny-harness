"""results.jsonl -> summary.json + summary.txt"""
import json, os, statistics as st, collections
H = os.path.dirname(os.path.abspath(__file__))
ALL = [json.loads(l) for l in open(os.path.join(H, "results.jsonl"))]
LADDER = ("argparse", "_pydecimal")
R = [r for r in ALL if r["task"] not in LADDER]       # main grid: 6 tasks x 3 models x 4 arms x 2 reps
LD = [r for r in ALL if r["task"] in LADDER]
MODELS = ["haiku", "sonnet", "opus"]; ARMS = ["full", "diff", "tool", "free"]
sh = lambda m: next(k for k in MODELS if k in m)
S = {"n": len(R), "n_all": len(ALL), "cost": round(sum(r["cost"] for r in ALL), 2), "cost_main": round(sum(r["cost"] for r in R), 2), "arms": {}, "by_model": {}, "by_task": {}, "problems": []}
def agg(rs):
    applied = [r for r in rs if r["status"] not in ("free_snippet",)]
    return dict(n=len(rs), fixed=sum(bool(r.get("fixed")) for r in applied), applied=len(applied),
                regress_runs=sum(r.get("regress", 0) > 0 for r in applied),
                collateral_runs=sum(r["lines_outside"] > 0 for r in applied),
                lines_outside=sum(r["lines_outside"] for r in applied),
                out_tok_mean=round(st.mean(r["out_tok"] for r in rs)), out_tok_median=round(st.median(r["out_tok"] for r in rs)),
                in_tok_mean=round(st.mean(r["in_tok"] for r in rs)),
                cost_mean=round(st.mean(r["cost"] for r in rs), 4), cost_sum=round(sum(r["cost"] for r in rs), 3),
                secs_mean=round(st.mean(r["secs"] for r in rs), 1), secs_median=round(st.median(r["secs"] for r in rs), 1),
                statuses=dict(collections.Counter(r["status"] for r in rs)))
for a in ARMS:
    S["arms"][a] = agg([r for r in R if r["arm"] == a])
    for m in MODELS:
        S["by_model"][f"{m}_{a}"] = agg([r for r in R if r["arm"] == a and sh(r["model"]) == m])
for t in sorted({r["task"] for r in R}):
    for a in ARMS:
        rs = [r for r in R if r["arm"] == a and r["task"] == t]
        if rs: S["by_task"][f"{t}_{a}"] = agg(rs) | {"file_lines": rs[0]["file_lines"]}
for r in R:
    if r["status"] not in ("ok", "free_snippet", "free_full") or (r["status"] != "free_snippet" and (not r.get("fixed") or r.get("regress") or r["lines_outside"])):
        S["problems"].append({k: r.get(k) for k in ("tag", "status", "fixed", "regress", "lines_changed", "lines_outside", "out_tok", "secs", "examples", "stop")})
# free arm: how often did Claude return the whole file unasked
fr = [r for r in R if r["arm"] == "free"]
S["free_full_share"] = f"{sum(r['status'] == 'free_full' for r in fr)}/{len(fr)}"
# ratios full vs diff/tool (same model+task+rep pairs)
key = lambda r: (r["model"], r["task"], r["rep"])
idx = {(key(r), r["arm"]): r for r in R}
for b in ("diff", "tool"):
    ro, rs_, rc = [], [], []
    for (k, a), r in idx.items():
        if a == "full" and (k, b) in idx:
            o = idx[(k, b)]; ro.append(r["out_tok"] / o["out_tok"]); rs_.append(r["secs"] / o["secs"]); rc.append(r["cost"] / o["cost"])
    if ro: S[f"full_vs_{b}"] = dict(pairs=len(ro), out_tok_x=round(st.median(ro), 1), secs_x=round(st.median(rs_), 1), cost_x=round(st.median(rc), 1))
# size ladder
src = open(os.path.join(H, "src", "_pydecimal.py")).read(); nl = src.count("\n")
S["ladder"] = {}
for r in LD:
    d = S["ladder"].setdefault(f"{sh(r['model'])}_{r['task']}_{r['arm']}", dict(n=0, fixed=0, trunc=0, out=[], secs=[], cost=[], reached=[]))
    d["n"] += 1; d["fixed"] += bool(r.get("fixed")) and r["status"] == "ok"; d["trunc"] += r["status"] == "truncated"
    d["out"].append(r["out_tok"]); d["secs"].append(r["secs"]); d["cost"].append(r["cost"])
    if r["status"] == "truncated" and r["task"] == "_pydecimal":
        i = src.find(r["reply"][-120:]); d["reached"].append(src[:i].count("\n") + 1 if i >= 0 else None)
for d in S["ladder"].values():
    for k in ("out", "secs", "cost"): d[k] = round(st.mean(d[k]), 3)
S["ladder"]["decimal_lines"] = nl
json.dump(S, open(os.path.join(H, "summary.json"), "w"), indent=1)
lines = [f"runs {S['n']}  cost ${S['cost']}  free returned whole file: {S['free_full_share']}"]
for a in ARMS:
    x = S["arms"][a]; lines.append(f"{a:5s} fixed {x['fixed']}/{x['applied']} regress {x['regress_runs']} collateral {x['collateral_runs']} (lines {x['lines_outside']}) out {x['out_tok_mean']} ${x['cost_mean']} {x['secs_mean']}s {x['statuses']}")
for k, x in S["by_model"].items():
    lines.append(f"  {k:12s} fixed {x['fixed']}/{x['applied']} coll {x['collateral_runs']} out {x['out_tok_mean']} ${x['cost_mean']} {x['secs_mean']}s")
for k, x in S["by_task"].items():
    lines.append(f"  {k:16s} lines {x['file_lines']} out {x['out_tok_mean']} ${x['cost_mean']} {x['secs_mean']}s fixed {x['fixed']}/{x['applied']} coll {x['collateral_runs']}")
for b in ("diff", "tool"):
    if f"full_vs_{b}" in S: lines.append(f"full vs {b}: {S[f'full_vs_{b}']}")
lines += [f"ladder {k}: {v}" for k, v in S["ladder"].items()]
lines.append("problems:"); lines += [json.dumps(p)[:400] for p in S["problems"]]
open(os.path.join(H, "summary.txt"), "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
