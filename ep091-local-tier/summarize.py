"""Cascade analysis: tier 1 local -> tier 2 Haiku 5.5 -> tier 3 Opus 5.6.
A task moves up only if the tier's code fails the 3 examples in the request (visible check).
Writes summary.json + summary.txt"""
import json, os, statistics as st
from collections import defaultdict, Counter
H = os.path.dirname(os.path.abspath(__file__))
R = {}
for l in open(os.path.join(H, "results.jsonl")):
    r = json.loads(l); R.setdefault(r["tag"], r)          # first copy wins
LOCAL = os.environ.get("LOCAL", "gemma")
by = defaultdict(dict)
for r in R.values(): by[(r["task"], r["rep"])][r["arm"]] = r
keys = sorted(k for k, v in by.items() if all(a in v for a in (LOCAL, "h55", "o56")))
S = dict(local=LOCAL, n=len(keys))
for a in (LOCAL, "h55", "o56"):
    rs = [by[k][a] for k in keys]
    S[a] = dict(solved=sum(r["solved"] for r in rs), visible_ok=sum(bool(r.get("visible_ok")) for r in rs),
                silent=sum(bool(r.get("visible_ok")) and not r["solved"] for r in rs),
                cost=round(sum(r["cost"] for r in rs), 4), secs_total=round(sum(r["secs"] for r in rs)), secs_median=st.median(r["secs"] for r in rs),
                out_tok_median=st.median(r["out_tok"] for r in rs), out_tok_total=sum(r["out_tok"] for r in rs),
                by_tier={t: sum(r["solved"] for r in rs if r["tier"] == t) for t in ("easy", "medium", "hard")})
steps, final, cost, secs, rows = Counter(), Counter(), 0.0, 0.0, []
for k in keys:
    path = []
    for a in (LOCAL, "h55", "o56"):
        r = by[k][a]; path.append(a); cost += r["cost"]; secs += r["secs"]
        if r.get("visible_ok") or a == "o56": break
    acc = by[k][path[-1]]
    steps[path[-1]] += 1
    final["correct" if acc["solved"] else ("silent_wrong" if acc.get("visible_ok") else "failed_examples")] += 1
    rows.append(dict(task=k[0], rep=k[1], tier=acc["tier"], answered_by=path[-1], solved=acc["solved"], passed=acc.get("passed"), total=acc.get("total"),
                     local_visible=bool(by[k][LOCAL].get("visible_ok")), local_solved=by[k][LOCAL]["solved"], local_error=by[k][LOCAL].get("error"),
                     local_first_fail=by[k][LOCAL].get("first_fail")))
S["cascade"] = dict(answered_by=dict(steps), final=dict(final), api_cost=round(cost, 4), secs_total=round(secs),
                    opus_share=round(steps["o56"] / len(keys), 4))
S["silent_rows"] = [r for r in rows if r["answered_by"] == LOCAL and not r["solved"]]
S["escalated_rows"] = [dict(task=r["task"], rep=r["rep"], why=r["local_error"] or (r["local_first_fail"] or {}).get("args", "")[:80]) for r in rows if r["answered_by"] != LOCAL]
S["per_task_local"] = {t: [by[(t, rep)][LOCAL]["solved"] for rep in range(3) if (t, rep) in by and LOCAL in by[(t, rep)]] for t in sorted({k[0] for k in keys})}
json.dump(S, open(os.path.join(H, "summary.json"), "w"), indent=1)
with open(os.path.join(H, "summary.txt"), "w") as f:
    f.write(json.dumps({k: v for k, v in S.items() if k not in ("silent_rows", "escalated_rows", "per_task_local")}, indent=1) + "\n")
    f.write("silent (local passed the examples, failed hidden tests):\n")
    for r in S["silent_rows"]: f.write(f"  {r['task']} r{r['rep']} {r['passed']}/{r['total']} {r['local_first_fail']}\n")
    f.write("escalated:\n")
    for r in S["escalated_rows"]: f.write(f"  {r}\n")
print(open(os.path.join(H, "summary.txt")).read())
