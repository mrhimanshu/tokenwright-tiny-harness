import json, statistics as st, collections
R = [json.loads(l) for l in open("results.jsonl")]
S = [json.loads(l) for l in open("smoke.jsonl")]
g = collections.defaultdict(list)
for r in R: g[(r["model"], r.get("mode", "easy"), r["target"])].append(r)
rows = []
for (m, mode, t), rs in sorted(g.items(), key=lambda x: (x[0][1] != "easy", x[0][1], x[0][2])):
    n = len(rs); q = sum(len(r["items"]) for r in rs)
    corr = sum(r["correct"] for r in rs); stale = sum(r["stale"] for r in rs); dis = sum(r.get("distractor", 0) for r in rs)
    fmt = sum(1 for r in rs for i in r["items"] if i["verdict"] == "other" and str(i["answer"]).rstrip("s") == str(i["current"]))
    row = dict(model=m, mode=mode, target=t, runs=n, questions=q, correct=corr, format_only=fmt, stale=stale, distractor=dis,
               tokens_med=int(st.median(r["input_tokens"] for r in rs)), fill_pct=round(100 * st.median(r["input_tokens"] for r in rs) / 1e6, 1),
               ttft_med=round(st.median(r["ttft_s"] for r in rs), 2), total_med=round(st.median(r["total_s"] for r in rs), 2),
               cost_med=round(st.median(r["cost_usd"] for r in rs), 4),
               commits=[r.get("commits_answer") for r in rs] if mode == "chain" else None)
    rows.append(row)
for row in rows: print(row)
spend = sum(r["cost_usd"] for r in R) + sum(r["cost_usd"] for r in S)
print("spend_usd", round(spend, 3), "calls", len(R) + len(S))
json.dump({"rows": rows, "spend_usd": round(spend, 3), "calls": len(R) + len(S)}, open("summary.json", "w"), indent=1)
