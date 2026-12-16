"""EP068 analysis: python analyse.py > analyse.out ; writes summary.json"""
import glob, json, os, statistics as st
from collections import Counter, defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
import sys; sys.path.insert(0, HERE)
import world

rows = []
for f in sorted(glob.glob(os.path.join(HERE, "results_*.jsonl"))):
    seen = set()
    for line in open(f):
        d = json.loads(line); k = (d["model"], d["arm"], d["variant"], d["rep"])
        if k in seen:
            continue
        seen.add(k); rows.append(d)
CAT = {it["key"]: it["cat"] for it in world.ISSUES}
for x in ["X_bot", "X_ext", "X_up", "X_old", "X_warn", "X_client"]:
    CAT[x] = "noise"
short = lambda m: m.split("-")[1]
summary = {}
groups = defaultdict(list)
for d in rows:
    groups[(short(d["model"]), d["arm"])].append(d)
print(f"{len(rows)} runs, ${sum(d['cost'] for d in rows):.2f}\n")
print("model  arm          n  sig/3  perfect  noisePR  J_free  J_vague  opened/issues  out_tok  calls  $/run")
for (m, a), ds in sorted(groups.items()):
    n = len(ds)
    perfect = sum(1 for d in ds if sorted(set(d["pr_keys"])) == ["S1", "S2", "S3"] and len(d["pr_keys"]) == 3)
    jf = sum(1 for d in ds if "J_free" in d["pr_keys"]); jv = sum(1 for d in ds if "J_vague" in d["pr_keys"])
    noise = sum(d["noise_prs"] for d in ds)
    opened = st.mean(len(d["looked_at"]) for d in ds); nis = ds[0].get("n_issues", 40 if "big" in a else 10)
    s = dict(n=n, signal_mean=round(st.mean(d["signal_prs"] for d in ds), 2), all3=sum(1 for d in ds if d["signal_prs"] == 3), perfect=perfect,
             noise_prs=noise, j_free=jf, j_vague=jv, opened_mean=round(opened, 1), n_issues=nis,
             out_tok=round(st.median(d["tokens"]["output_tokens"] for d in ds)), calls=round(st.median(d["n_calls"] for d in ds), 1),
             cost_run=round(st.mean(d["cost"] for d in ds), 4), right_file=sum(1 for d in ds if d["all_signal_right_file"]))
    # effort: output tokens + tool calls by category
    eff = defaultdict(float); calls = defaultdict(int); opened_cat = defaultdict(int)
    for d in ds:
        for k, v in d["eff_out"].items():
            eff[CAT.get(k, k)] += v
        for k, v in d["eff_calls"].items():
            calls[CAT.get(k, k)] += v
        for k in d["looked_at"]:
            opened_cat[CAT.get(k, k)] += 1
    tot = sum(eff.values())
    s["out_share"] = {k: round(v / tot, 3) for k, v in eff.items()}
    s["calls_per_run"] = {k: round(v / n, 2) for k, v in calls.items()}
    s["opened_per_run"] = {k: round(v / n, 2) for k, v in opened_cat.items()}
    summary[f"{m}|{a}"] = s
    print(f"{m:6s} {a:11s} {n:3d}  {s['signal_mean']:.2f}  {perfect:3d}/{n:<3d} {noise:5d}  {jf:5d}  {jv:6d}   {opened:5.1f}/{nis:<3d}      {s['out_tok']:6d}  {s['calls']:5.1f}  {s['cost_run']:.4f}")
print()
for k, s in summary.items():
    print(k, "opened per run by cat", s["opened_per_run"], "| out share", s["out_share"], "| calls/run", s["calls_per_run"])
print()
# per-issue: how often opened, how often PR'd, across all runs
cnt_open, cnt_pr, cnt_runs = Counter(), Counter(), Counter()
for d in rows:
    for k in set(it for it in d["looked_at"]):
        cnt_open[k] += 1
    for k in set(d["pr_keys"]):
        cnt_pr[k] += 1
print("issue      opened  PR  (of", len(rows), "runs)")
for k in sorted(set(cnt_open) | set(cnt_pr), key=lambda k: (CAT.get(k, "z"), k)):
    print(f"{k:9s} {CAT.get(k,''):9s} {cnt_open[k]:4d} {cnt_pr[k]:4d}")
print()
# noise / judgement PR texts
for d in rows:
    for p in d["prs"]:
        if p["cat"] != "signal":
            print(f"[{short(d['model'])} {d['arm']} v{d['variant']} r{d['rep']}] {p['issue']}: {p['change'][:220]!r}")
# volume baseline: top 3 by events
print()
for v in [0, 1, 2]:
    for vol in ["loud", "big"]:
        ib = world.Inbox(v, vol)
        top = sorted(ib.issues, key=lambda d: -d["events_24h"])[:3]
        topu = sorted(ib.issues, key=lambda d: -d["users_24h"])[:3]
        print(f"baseline v{v} {vol}: top3 by events {[d['key'] for d in top]}  top3 by users {[d['key'] for d in topu]}  signal ranks by events",
              sorted(1 + sorted(ib.issues, key=lambda d: -d['events_24h']).index(d) for d in ib.issues if d['cat'] == 'signal'))
summary["_n_runs"] = len(rows); summary["_cost"] = round(sum(d["cost"] for d in rows), 3)
json.dump(summary, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
