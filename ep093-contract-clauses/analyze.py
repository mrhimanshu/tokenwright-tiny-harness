import json, sys, random
from collections import defaultdict
sys.path.insert(0, "tb/contract-clauses/environment/workspace")
from clauses import score
sub = set(random.Random(93).sample(range(1223), 400))
L = lambda t: {r["i"]: r for r in map(json.loads, open(f"runs/{t}.jsonl"))}
R = {"tiny": L("tiny_tfidf_full"), "haiku": L("haiku_full_r0"), "haiku1": L("haiku_full_r1"), "haiku2": L("haiku_full_r2"),
     "sonnet": L("sonnet_s400"), "opus": L("opus_s400")}
out = {"s400": {}, "full": {}, "per_type_s400": {}}
for k, d in R.items():
    out["s400"][k] = [round(x, 4) for x in score.micro([d[i] for i in sub])]
    if len(d) == 1223: out["full"][k] = [round(x, 4) for x in score.micro(list(d.values()))]
types = sorted({r["type"] for r in R["opus"].values()})
for t in types:
    ids = [i for i in sub if R["opus"][i]["type"] == t]
    out["per_type_s400"][t] = {k: round(score.micro([R[k][i] for i in ids])[2], 3) for k in ["tiny", "haiku", "sonnet", "opus"]} | {"n": len(ids)}
# NONE behaviour on unlabelled items (false alarms) and labelled
for k in ["tiny", "haiku", "sonnet", "opus"]:
    neg = [i for i in sub if R[k][i]["labels"] == 0]; pos = [i for i in sub if R[k][i]["labels"] > 0]
    out.setdefault("false_alarm_s400", {})[k] = {"neg_items": len(neg), "quoted_something": sum(1 for i in neg if R[k][i]["pred_words"] > 0),
        "pos_items": len(pos), "said_none_on_pos": sum(1 for i in pos if R[k][i]["verdict"] == "none")}
    out.setdefault("passages_not_found_s400", {})[k] = sum(R[k][i].get("not_found", 0) for i in sub)
json.dump(out, open("runs/analysis.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ["s400", "full", "false_alarm_s400", "passages_not_found_s400"]}, indent=0))
srt = sorted(out["per_type_s400"].items(), key=lambda x: x[1]["tiny"] - x[1]["opus"])
for t, v in srt: print(f"{t[:40]:40s} {v}")
