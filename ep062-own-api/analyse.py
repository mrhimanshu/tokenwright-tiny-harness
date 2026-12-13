"""EP062 analysis: per writer x arm x task, how many generated scripts ran correctly against the live API."""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
recs, seen = [], set()
for l in open(os.path.join(HERE, "results.jsonl")):
    j = json.loads(l); k = (j["writer"], j["arm"], j["task"], j["rep"])
    if k in seen: continue
    seen.add(k); recs.append(j)
W = ["haiku", "sonnet", "opus"]; A = ["blind", "changelog"]
tasks = list(dict.fromkeys(r["task"] for r in recs))
P = lambda a, b: f"{a}/{b} ({100*a/b:.0f}%)" if b else "-"
out, summary = [], {}
out.append("## Working scripts (ran without error AND printed the right answer)\n")
out.append("| writer | arm | correct | ran | status counts | cost |")
out.append("|---|---|---|---|---|---|")
for w in W:
    for a in A:
        rs = [r for r in recs if r["writer"] == w and r["arm"] == a]
        if not rs: continue
        c = sum(r["correct"] for r in rs); ran = sum(r["status"] == "ran" for r in rs)
        st = collections.Counter(r["status"] for r in rs)
        cost = sum(r["cost"] for r in rs)
        summary[f"{w}/{a}"] = dict(n=len(rs), correct=c, ran=ran, status=dict(st), cost=round(cost, 3))
        out.append(f"| {w} | {a} | {P(c, len(rs))} | {P(ran, len(rs))} | {dict(st)} | ${cost:.2f} |")
out.append("\n## Per task: correct / n (all writers pooled)\n")
out.append("| task | blind | changelog | blind traps |")
out.append("|---|---|---|---|")
for t in tasks:
    row = []
    for a in A:
        rs = [r for r in recs if r["task"] == t and r["arm"] == a]
        row.append(P(sum(r["correct"] for r in rs), len(rs)))
    tr = collections.Counter(x for r in recs if r["task"] == t and r["arm"] == "blind" for x in r["traps"])
    out.append(f"| {t} | {row[0]} | {row[1]} | {dict(tr)} |")
out.append("\n## Per task x writer: correct/n blind -> changelog\n")
out.append("| task | " + " | ".join(W) + " |"); out.append("|---|" + "---|" * len(W))
for t in tasks:
    cells = []
    for w in W:
        v = []
        for a in A:
            rs = [r for r in recs if r["task"] == t and r["arm"] == a and r["writer"] == w]
            v.append(f"{sum(r['correct'] for r in rs)}/{len(rs)}" if rs else "-")
        cells.append(" -> ".join(v))
    out.append(f"| {t} | " + " | ".join(cells) + " |")
out.append("\n## Model IDs written for cheapest_model\n")
for w in W:
    for a in A:
        ids = collections.Counter(",".join(r["models_in_code"]) for r in recs if r["task"] == "cheapest_model" and r["writer"] == w and r["arm"] == a)
        if ids: out.append(f"- {w}/{a}: {dict(ids)}")
out.append("\n## Error messages seen (first line, counts)\n")
em = collections.Counter()
for r in recs:
    if r["status"] != "ran":
        last = [x for x in r["stderr"].strip().splitlines() if x.strip()]
        em[(last[-1][:150] if last else r["status"])] += 1
for m, c in em.most_common(15): out.append(f"- {c}x {m}")
tot = sum(r["cost"] for r in recs)
out.append(f"\nTotal writer cost ${tot:.2f} (excludes the tiny cost of running the scripts), n={len(recs)} scripts.")
print("\n".join(out))
json.dump(summary, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
