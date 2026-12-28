"""Offline cascade on the 400-item subset: the tiny model screens each item; only items whose best sentence scores at
least G go to Claude (its saved reply is used); the rest are answered NONE. No new API calls."""
import json, sys
sys.path.insert(0, "tb/contract-clauses/environment/workspace")
from clauses import score
T = {r["i"]: r for r in map(json.loads, open("runs/tiny_tfidf_full.jsonl"))}
out = {}
for big in ["opus_s400", "sonnet_s400"]:
    C = {r["i"]: r for r in map(json.loads, open(f"runs/{big}.jsonl"))}
    S = json.load(open(f"runs/{big}.summary.json"))
    per_item = S["cost_list_usd"] / S["n"]
    res = []
    for G in [0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5]:
        rows, calls = [], 0
        for i, c in C.items():
            if T[i]["maxp"] >= G:
                rows.append(c); calls += 1
            else:
                rows.append({**c, "pred_words": 0, "correct_words": 0, "found": 0})
        p, r, f = score.micro(rows)
        missed = sum(1 for i, c in C.items() if T[i]["maxp"] < G and c["labels"] > 0)
        res.append({"gate": G, "calls": calls, "share": calls / len(C), "f1": round(f, 4), "precision": round(p, 4), "recall": round(r, 4),
                    "labelled_items_skipped": missed, "cost_per_1223_usd": round(per_item * calls / len(C) * 1223, 2)})
    full = score.micro(list(C.values()))[2]
    out[big] = {"alone_f1": round(full, 4), "alone_cost_per_1223_usd": round(per_item * 1223, 2), "cascade": res}
    print(big, round(full, 4), round(per_item * 1223, 2))
    for x in res: print("  ", x)
json.dump(out, open("runs/cascade.json", "w"), indent=1)
