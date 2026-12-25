import json, collections, statistics as st
R = [json.loads(l) for l in open("results.jsonl")]; V = [json.loads(l) for l in open("results_vague.jsonl")]
EASY = ["invoice", "ratelimit", "duration", "slug", "leaderboard", "splitbill"]; HARD = ["parking", "ledger"]
out = {}
def agg(rows, label):
    g = collections.defaultdict(list)
    for r in rows: g[(r["model"], r["arm"])].append(r)
    res = {}
    for (m, a), rr in sorted(g.items()):
        res[f"{m}|{a}"] = dict(runs=len(rr), solved=sum(r["solved"] for r in rr), checks=sum(r["passed"] for r in rr), checks_total=sum(r["total"] for r in rr),
                               pct=round(100 * sum(r["passed"] for r in rr) / sum(r["total"] for r in rr), 1),
                               mean_cost=round(sum(r["cost"] for r in rr) / len(rr), 5), median_secs=round(st.median(r["secs"] for r in rr), 1),
                               mean_secs=round(sum(r["secs"] for r in rr) / len(rr), 1), median_out=st.median(r["out_tok"] for r in rr),
                               median_lines=st.median(r["code_lines"] for r in rr), total_cost=round(sum(r["cost"] for r in rr), 3),
                               owner_cost=round(sum(r.get("owner_cost", 0) for r in rr), 3))
    out[label] = res
    print(label)
    for k, v in res.items(): print(f"  {k:28s} runs {v['runs']:2d} solved {v['solved']:2d} checks {v['checks']}/{v['checks_total']} ({v['pct']}%) cost {v['mean_cost']:.4f} med {v['median_secs']}s mean {v['mean_secs']}s out {v['median_out']} lines {v['median_lines']}")
agg([r for r in R if r["task"] in EASY], "clear_easy"); agg([r for r in R if r["task"] in HARD], "clear_hard"); agg(R, "clear_all"); agg(V, "vague")
fails = collections.Counter((r["model"], r["arm"], r["task"], f) for r in V for f in r["fails"])
out["vague_fails"] = {"|".join(k): n for k, n in sorted(fails.items())}
out["spend"] = dict(clear=round(sum(r["cost"] for r in R), 2), vague=round(sum(r["cost"] for r in V), 2), owner=round(sum(r["owner_cost"] for r in V), 2))
out["spend"]["total"] = round(sum(out["spend"].values()), 2)
print(out["spend"])
json.dump(out, open("summary.json", "w"), indent=1)
