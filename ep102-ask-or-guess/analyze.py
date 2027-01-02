"""Summarise results.jsonl -> summary.json + printed tables."""
import json, os, collections, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(H, "results.jsonl"))]
ARMS = ["terse", "guide", "ask", "askplus", "full"]; MODELS = ["claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"]
TASKS = ["refund", "discount", "lowstock", "idem", "cents", "timezone"]
def agg(rs):
    if not rs: return None
    s = lambda k: sum(r[k][0] for r in rs); n = lambda k: sum(r[k][1] for r in rs)
    return dict(n=len(rs), solved=sum(r["solved"] for r in rs), hid=[sum(r["hidden_pass"] for r in rs), sum(r["hidden_n"] for r in rs)],
                spec=[s("spec"), n("spec")], house=[s("house"), n("house")], ask=[s("ask"), n("ask")],
                asked_runs=sum(r["questions"] > 0 for r in rs), questions=sum(r["questions"] for r in rs),
                visible_ok=sum(r["visible_ok"] for r in rs), finished=sum(r["finished"] for r in rs),
                cost=round(sum(r["cost"] for r in rs), 4), med_lines=st.median(r["lines_added"] for r in rs), med_secs=st.median(r["secs"] for r in rs),
                med_turns=st.median(r["turns"] for r in rs))
out = dict(n_runs=len(R), total_cost=round(sum(r["cost"] for r in R), 2), groups={}, by_task={}, fails={}, asked_vs_not={}, all_models={})
for m in MODELS:
    for a in ARMS:
        g = agg([r for r in R if r["model"] == m and r["arm"] == a])
        if g: out["groups"][f"{m}|{a}"] = g
        for t in TASKS:
            g = agg([r for r in R if r["model"] == m and r["arm"] == a and r["task"] == t])
            if g: out["by_task"][f"{m}|{a}|{t}"] = g
        c = collections.Counter(k for r in R if r["model"] == m and r["arm"] == a for k, v in r["hidden"].items() if not v)
        out["fails"][f"{m}|{a}"] = c.most_common()
        if a in ("ask", "askplus"):
            rs = [r for r in R if r["model"] == m and r["arm"] == a]
            out["asked_vs_not"][f"{m}|{a}"] = dict(asked=agg([r for r in rs if r["questions"]]), not_asked=agg([r for r in rs if not r["questions"]]))
for a in ARMS:
    out["all_models"][a] = agg([r for r in R if r["arm"] == a])
    for grp, ts in (("build", TASKS[:4]), ("fix", TASKS[4:])):
        out["all_models"][f"{a}|{grp}"] = agg([r for r in R if r["arm"] == a and r["task"] in ts])
json.dump(out, open(os.path.join(H, "summary.json"), "w"), indent=1)
pc = lambda x: f"{100 * x[0] / x[1]:5.1f}%" if x[1] else "  -  "
print(f"runs {out['n_runs']}  cost ${out['total_cost']}")
print(f"{'model|arm':28} {'n':>3} {'solved':>7} {'hidden':>7} {'spec':>7} {'house':>7} {'ask':>7} {'askedRuns':>9} {'q':>4} {'vis':>4} {'$':>7} {'lines':>5}")
for k, g in out["groups"].items():
    print(f"{k[7:]:28} {g['n']:3} {g['solved']:4}/{g['n']:<2} {pc(g['hid'])} {pc(g['spec'])} {pc(g['house'])} {pc(g['ask'])} {g['asked_runs']:9} {g['questions']:4} {g['visible_ok']:4} {g['cost']:7.3f} {g['med_lines']:5}")
print("\nall models, by arm / build vs fix")
for k, g in out["all_models"].items():
    if g: print(f"{k:16} n={g['n']:3} solved {g['solved']:3} ({100*g['solved']/g['n']:.0f}%) ask-tests {pc(g['ask'])} asked_runs {g['asked_runs']}")
print("\nsolved by task (terse | guide | ask | askplus | full), summed over models")
for t in TASKS:
    row = []
    for a in ARMS:
        rs = [r for r in R if r["arm"] == a and r["task"] == t]; row.append(f"{sum(r['solved'] for r in rs):2}/{len(rs):<2}")
    print(f"{t:9}", " | ".join(row))
print("\nasked vs not (ask arms)")
for k, v in out["asked_vs_not"].items():
    f = lambda g: f"{g['solved']}/{g['n']}" if g else "-"
    print(f"{k[7:]:24} asked {f(v['asked'])}  not asked {f(v['not_asked'])}")
print("\ntop fails terse:")
for m in MODELS:
    print(m[7:], out["fails"].get(f"{m}|terse", [])[:6])
