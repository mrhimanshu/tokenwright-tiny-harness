"""results.jsonl -> summary.json + summary.txt (re-checks banned patterns on stripped code)"""
import json, os, sys, statistics as st, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from tasks import TASKS, EASY, HARD, VHARD
from codescan import banned_hits
R = []
seen = set()
for l in open(os.path.join(H, "results.jsonl")):
    r = json.loads(l)
    if r["tag"] in seen: continue
    seen.add(r["tag"])
    code = open(os.path.join(H, "files", r["tag"] + ".py")).read()
    r["banned"] = banned_hits(code, TASKS[r["task"]]["banned"])
    r["solved"] = r.get("passed") == r["total"] and not r["banned"]
    r["arm"] = r["tag"].split("_")[0] + ("_low" if r["effort"] == "low" else "")
    r["tier"] = "easy" if r["task"] in EASY else "hard" if r["task"] in HARD else "vhard"
    R.append(r)
ARMS = ["h55_low", "h55", "s56_low", "s55", "s56", "o55", "o56"]
NAMES = {"h55_low": "Haiku 5.5 low", "h55": "Haiku 5.5", "s56_low": "Sonnet 5.6 low", "s55": "Sonnet 5.5", "s56": "Sonnet 5.6", "o55": "Opus 5.5", "o56": "Opus 5.6"}
S = dict(arms={}, n_runs=len(R), cost=round(sum(r["cost"] for r in R), 2), tasks=list(TASKS), cases=sum(TASKS[t]["n"] for t in TASKS))
lines = []
for a in ARMS:
    rs = [r for r in R if r["arm"] == a]
    if not rs: continue
    # suite cost: mean cost per task, summed over the 12 tasks (one attempt at each)
    per_task = collections.defaultdict(list)
    for r in rs: per_task[r["task"]].append(r)
    suite_cost = sum(st.mean(x["cost"] for x in v) for v in per_task.values())
    suite_secs = sum(st.mean(x["secs"] for x in v) for v in per_task.values())
    suite_tok = sum(st.mean(x["out_tok"] for x in v) for v in per_task.values())
    d = dict(name=NAMES[a], runs=len(rs), solved=sum(r["solved"] for r in rs), tasks=len(per_task),
             cases_passed=sum(r.get("passed", 0) for r in rs), cases_total=sum(r["total"] for r in rs),
             fails=[dict(tag=r["tag"], passed=r.get("passed"), total=r["total"], banned=r["banned"], error=r.get("error"), first=(r.get("fails") or [None])[0]) for r in rs if not r["solved"]],
             out_tok_mean=round(st.mean(r["out_tok"] for r in rs)), secs_mean=round(st.mean(r["secs"] for r in rs), 1),
             cost_mean=round(st.mean(r["cost"] for r in rs), 4), suite_cost=round(suite_cost, 3), suite_secs=round(suite_secs), suite_tok=round(suite_tok),
             stops=dict(collections.Counter(r["stop"] for r in rs)),
             by_tier={t: dict(runs=len([r for r in rs if r["tier"] == t]), solved=sum(r["solved"] for r in rs if r["tier"] == t),
                              out_tok=round(st.mean([r["out_tok"] for r in rs if r["tier"] == t] or [0])),
                              cost=round(st.mean([r["cost"] for r in rs if r["tier"] == t] or [0]), 4),
                              secs=round(st.mean([r["secs"] for r in rs if r["tier"] == t] or [0]), 1)) for t in ["easy", "hard", "vhard"]},
             by_task={t: dict(solved=sum(x["solved"] for x in v), n=len(v), out=round(st.mean(x["out_tok"] for x in v)), cost=round(st.mean(x["cost"] for x in v), 4), secs=round(st.mean(x["secs"] for x in v), 1), lines=round(st.mean(x["code_lines"] for x in v))) for t, v in per_task.items()})
    S["arms"][a] = d
    lines.append(f"{NAMES[a]:15s} runs {len(rs):3d} solved {d['solved']:3d}  cases {d['cases_passed']}/{d['cases_total']}  out {d['out_tok_mean']:6d}  {d['secs_mean']:5.1f}s  ${d['cost_mean']:.4f}/run  suite(12 tasks) ${suite_cost:.3f} {suite_secs:.0f}s {suite_tok:.0f} tok")
    for f in d["fails"]: lines.append(f"     FAIL {f}")
json.dump(S, open(os.path.join(H, "summary.json"), "w"), indent=1)
txt = "\n".join(lines) + f"\nruns {len(R)}  total ${S['cost']}\n"
open(os.path.join(H, "summary.txt"), "w").write(txt); print(txt)
