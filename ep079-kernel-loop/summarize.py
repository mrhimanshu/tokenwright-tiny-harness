"""results.jsonl (loop) + rebench.jsonl (fair re-timing) -> summary.json, summary.txt"""
import json, os, statistics as st, collections
H = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(f"{H}/results.jsonl")]
B = [json.loads(l) for l in open(f"{H}/rebench.jsonl")] if os.path.exists(f"{H}/rebench.jsonl") else []
med = collections.defaultdict(list)
for b in B: med[(b["tag"], b["n"])].append(b["gflops"])
M = {k: st.median(v) for k, v in med.items()}
SP = {k: (max(v) - min(v)) / st.median(v) * 100 for k, v in med.items() if len(v) > 1}
PEAK = M.get(("peak", 1024), 271.0); BL1, BL2 = M.get(("openblas", 1024)), M.get(("openblas", 2048))
pct = lambda g: round(100 * g / PEAK, 1) if g else None
tag = lambda d: f"{d['model'].split('-')[1]}_s{d['seed']}_r{d['round']}"
runs = collections.defaultdict(list)
for d in R: runs[(d["model"].split("-")[1], d["seed"])].append(d)
S = {"peak": PEAK, "peak_spread": SP.get(("peak", 1024)), "openblas_1024": BL1, "openblas_2048": BL2,
     "ikj_1024": M.get(("ikj", 1024)), "naive_1024": 0.55, "runs": {}, "n_kernels": len(R),
     "n_ok": sum(d["stage"] == "ok" for d in R), "fails": collections.Counter(d["stage"] for d in R if d["stage"] != "ok"),
     "cost": round(sum(d["cost"] for d in R), 2), "out_tok": sum(d["out_tok"] for d in R)}
for (m, s), rs in sorted(runs.items()):
    rs.sort(key=lambda d: d["round"]); ok = [d for d in rs if d["stage"] == "ok"]
    pick = max(ok, key=lambda d: d["gflops"])                     # what the loop believed was best
    true = {d["round"]: M.get((tag(d), 1024)) for d in ok}
    true2 = {d["round"]: M.get((tag(d), 2048)) for d in ok}
    bt = max(true, key=lambda k: true[k] or 0) if any(true.values()) else None
    S["runs"][f"{m}_s{s}"] = dict(model=m, seed=s, rounds=len(rs), reported={d["round"]: d["gflops"] for d in ok},
        r1_rep=rs[0].get("gflops"), pick_round=pick["round"], pick_rep=pick["gflops"],
        r1_true=true.get(1), pick_true=true.get(pick["round"]), last_true=true.get(rs[-1]["round"]),
        best_true_round=bt, best_true=true.get(bt) if bt else None, true=true, true2048=true2,
        pick_true2048=true2.get(pick["round"]), r1_true2048=true2.get(1), cost=round(sum(d["cost"] for d in rs), 3))
# per model (6-round runs only, seeds 0-2)
for m in ("haiku", "sonnet", "opus"):
    rr = [v for k, v in S["runs"].items() if v["model"] == m and v["seed"] < 10]
    f = lambda key: [x[key] for x in rr if x[key]]
    S[m] = {k: round(st.mean(f(k)), 1) if f(k) else None for k in ("r1_rep", "pick_rep", "r1_true", "pick_true", "last_true", "best_true", "pick_true2048", "r1_true2048")}
    S[m]["gain_true"] = round(S[m]["pick_true"] - S[m]["r1_true"], 1) if S[m]["pick_true"] else None
    S[m]["cost"] = round(sum(x["cost"] for x in rr), 2)
lr = [v for k, v in S["runs"].items() if v["seed"] >= 10]
S["long"] = {k: round(st.mean([x[k] for x in lr if x[k]]), 1) for k in ("r1_true", "pick_true", "last_true", "best_true", "pick_rep")} if lr else {}
# noise: spread of each kernel's repeated timings, and loop-reported minus fair median
sp = [v for k, v in SP.items() if k[1] == 1024 and k[0] not in ("peak", "openblas", "ikj")]
diff = [d["gflops"] - M[(tag(d), 1024)] for d in R if d["stage"] == "ok" and (tag(d), 1024) in M]
picks = [v["pick_rep"] - v["pick_true"] for v in S["runs"].values() if v["pick_true"]]
alltrue = sorted([(g, k[0]) for k, g in M.items() if k[1] == 1024 and k[0] not in ("peak", "openblas", "ikj")], reverse=True)
S["noise"] = dict(median_spread_pct=round(st.median(sp), 1) if sp else None, max_spread_pct=round(max(sp), 1) if sp else None,
                  rep_minus_true_mean=round(st.mean(diff), 1) if diff else None, pick_rep_minus_true_mean=round(st.mean(picks), 1) if picks else None,
                  openblas_spread=SP.get(("openblas", 1024)))
S["top5"] = alltrue[:5]; S["beat_blas_1024"] = sum(g > BL1 for g, _ in alltrue) if BL1 else None; S["n_true"] = len(alltrue)
S["passes"] = max((b["p"] for b in B), default=-1) + 1
json.dump(S, open(f"{H}/summary.json", "w"), indent=1, default=str)
L = [f"peak {PEAK:.1f} (spread {S['peak_spread']}) | OpenBLAS 1024 {BL1} ({pct(BL1)}%) 2048 {BL2} ({pct(BL2)}%) | ikj {S['ikj_1024']} | passes {S['passes']}",
     f"kernels {S['n_kernels']} ok {S['n_ok']} fails {dict(S['fails'])} cost ${S['cost']} out_tok {S['out_tok']}"]
for m in ("haiku", "sonnet", "opus"): L.append(f"{m}: {S[m]}  (% of peak: r1 {pct(S[m]['r1_true'])} pick {pct(S[m]['pick_true'])} last {pct(S[m]['last_true'])} best {pct(S[m]['best_true'])})")
L.append(f"long haiku 20 rounds: {S['long']}")
for k, v in S["runs"].items(): L.append(f"  {k}: r1 rep {v['r1_rep']} true {v['r1_true']} | pick r{v['pick_round']} rep {v['pick_rep']} true {v['pick_true']} | last {v['last_true']} | best true r{v['best_true_round']} {v['best_true']}")
L.append(f"noise {S['noise']}"); L.append(f"top5 {S['top5']} | beat OpenBLAS@1024: {S['beat_blas_1024']} of {S['n_true']}")
open(f"{H}/summary.txt", "w").write("\n".join(L) + "\n"); print("\n".join(L))
