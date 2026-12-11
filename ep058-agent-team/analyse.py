"""EP058 analysis -> summary.json + printed table."""
import json, glob, os, statistics as st
from collections import defaultdict
from car import evaluate, KNOBS
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
seen, R = set(), defaultdict(list)
for d in rows:
    k = (d["arm"], d["model"], d["rep"])
    if k in seen: continue
    seen.add(k); R[(d["arm"], d["model"])].append(d)
pct = lambda v: round((v - 350) / 350 * 100, 2)
S = {"baseline": 350.0, "global_best_known": 316.45, "global_best_pct": pct(316.45), "arms": {}, "cost_total": round(sum(d["cost"] for d in rows), 3)}
for (arm, m), ds in sorted(R.items()):
    best = [d["best_drag"] for d in ds]
    final = [d["final_drag"] for d in ds if d["final_drag"] is not None]
    a = dict(n=len(ds), best=best, best_pct=[pct(b) for b in best], median_best=st.median(best), median_pct=pct(st.median(best)),
             min_best=min(best), max_best=max(best), wall_s=[d["wall_s"] for d in ds], median_wall=st.median(d["wall_s"] for d in ds),
             cost=round(sum(d["cost"] for d in ds), 4), cost_per_run=round(sum(d["cost"] for d in ds) / len(ds), 4),
             sims=[d["info"].get("sims") for d in ds])
    if final: a["final"] = final
    if arm.startswith("team"):
        uniq = []
        for d in ds:
            L = json.load(open(os.path.join(HERE, "traces", f"{arm}_{m}_{d['rep']}.json")))["log"]
            rounds = sorted({r["round"] for r in L})
            uniq.append([len({tuple(round(v, 2) for v in r["x"].values()) for r in L if r["round"] == q}) for q in rounds])
            # how many agents in the final round submitted the exact board-best design from before that round
        a["unique_designs_per_round"] = uniq
        a["unique_last_round"] = [u[-1] for u in uniq]
        a["rounds"] = len(uniq[0])
    if arm == "solo":
        a["sim_rounds_sequential"] = [d["info"]["sims"] for d in ds]
    if arm == "surrogate":
        a["final_pred"] = [d.get("final_pred") for d in ds]
        a["pred_minus_true"] = [round(d["final_pred"] - d["final_drag"], 2) for d in ds if d.get("final_pred") is not None]
        a["n_preds"] = [d["info"].get("n_preds") for d in ds]
    if arm == "specialists":
        L = json.load(open(os.path.join(HERE, "traces", f"specialists_{m}_{ds[0]['rep']}.json")))["log"]
        comb = [r for r in L if r["who"] == "combined"][-1]["x"]
        nose_only = {k: 0.0 for k in KNOBS}; nose_only.update({k: comb[k] for k in ("nose_slope", "nose_radius")})
        e = evaluate(nose_only)
        a["nose_alone"] = dict(x={k: comb[k] for k in ("nose_slope", "nose_radius")}, drag=e["drag"], nose_local=e["local"]["nose"],
                              nose_local_change_pct=round((e["local"]["nose"] - 87.5) / 87.5 * 100, 1), drag_pct=pct(e["drag"]))
        a["combined_local"] = [r for r in L if r["who"] == "combined"][-1]["local"]
    S["arms"][f"{arm}/{m}"] = a
    print(f"{arm:12s} {m:6s} n={len(ds)} median {a['median_best']} ({a['median_pct']}%) range {a['min_best']}-{a['max_best']} wall {a['median_wall']}s ${a['cost_per_run']}/run",
          a.get("unique_last_round", ""), a.get("pred_minus_true", ""), a.get("sims") if arm in ("solo", "surrogate") else "")
json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print("total cost", S["cost_total"])
print(json.dumps(S["arms"]["specialists/haiku"]["nose_alone"]))
