"""analyse.py: summary tables for EP073. Uses judge.jsonl (judge.py) for inline/side answer grades when present."""
import json, os, statistics as st, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for f in ["results.jsonl"] for l in open(os.path.join(HERE, f))]
J = {}
if os.path.exists(os.path.join(HERE, "judge.jsonl")):
    for l in open(os.path.join(HERE, "judge.jsonl")):
        x = json.loads(l); J[(x["model"], x["arm"], x["repo"], x["rep"], x["qid"])] = x
med = lambda v: st.median(v) if v else 0
summary = {}
for model in sorted({x["model"] for x in R}):
    print(f"\n===== {model}")
    for arm in ["base", "inline", "side", "steer"]:
        xs = [x for x in R if x["model"] == model and x["arm"] == arm]
        if not xs:
            continue
        n = len(xs)
        ok = sum(x["ok"] for x in xs)
        vis = sum(x["visible_pass"] for x in xs)
        nud = sum(1 for x in xs if x["nudges"])
        stop_after_q = sum(1 for x in xs for s in x["stops_early"] if s["after_question"])
        tot_in = [x["tokens"]["input_tokens"] + x["tokens"]["cache_creation_input_tokens"] + x["tokens"]["cache_read_input_tokens"] for x in xs]
        out = [x["tokens"]["output_tokens"] for x in xs]
        cost = [x["cost"] + x["side_cost"] for x in xs]
        side_cost = [x["side_cost"] for x in xs]
        turns = [x["turns"] for x in xs]
        secs = [x["secs"] for x in xs]
        row = dict(n=n, ok=ok, visible=vis, runs_nudged=nud, stops_after_question=stop_after_q, med_turns=med(turns), med_out=med(out),
                   med_tokens_in=med(tot_in), mean_cost=round(st.mean(cost), 5), mean_side_cost=round(st.mean(side_cost), 5), med_secs=med(secs))
        if arm == "steer":
            row["left_alone"] = sum(x["steer"]["left_alone"] for x in xs)
            row["others_ok"] = sum(x["steer"]["others_ok"] for x in xs)
            row["touched_before_msg"] = sum(1 for x in xs for q in x["qa"] if q["id"] == "steer" and any(c.startswith(x["repo"] and "") for c in q.get("changed_before", [])))
        qs = collections.defaultdict(lambda: collections.Counter())
        for x in xs:
            for q in x["qa"]:
                if q["id"] == "steer":
                    continue
                j = J.get((x["model"], arm, x["repo"], x["rep"], q["id"]))
                lab = j["label"] if j else (q.get("label") or ("Y" if q.get("ok") else "n"))
                qs[q["id"]][lab] += 1
                if arm == "inline":
                    qs[q["id"] + "_kept_working"][q.get("kept_working")] += 1
        row["questions"] = {k: dict(v) for k, v in qs.items()}
        summary[f"{model}|{arm}"] = row
        print(arm, json.dumps(row))
json.dump(summary, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
