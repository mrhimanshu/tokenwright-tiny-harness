"""EP067 analysis: per model x arm x task kind. Writes summary.json and prints tables."""
import glob, json, os, statistics as st
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "results_*.jsonl"))):
    rows += [json.loads(l) for l in open(f)]
seen, R = set(), []
for r in rows:  # dedupe, first copy wins
    k = (r["model"], r["arm"], r["task"], r["rep"])
    if k not in seen:
        seen.add(k); R.append(r)
M = lambda r: r["model"].split("-")[1]
med = lambda xs: round(st.median(xs), 2) if xs else None
mean = lambda xs: round(sum(xs) / len(xs), 3) if xs else None
out = {"n_runs": len(R), "cost_total": round(sum(r["cost"] for r in R), 3), "by": {}, "by_task": {}}
g = defaultdict(list)
for r in R:
    g[(M(r), r["arm"], r["kind"])].append(r); g[(M(r), r["arm"], "all")].append(r)
print(f"runs {len(R)}  cost ${out['cost_total']}")
print(f"{'model':7s} {'arm':9s} {'kind':6s} {'n':>3s} {'acc':>5s} {'wall_med':>8s} {'wall_mean':>9s} {'rounds':>6s} {'calls':>5s} {'multi%':>6s} {'out_tok':>7s} {'in_tok':>7s} {'cost':>8s} {'bad':>4s}")
for k in sorted(g):
    rs = g[k]
    tin = [r["tokens"]["input_tokens"] + r["tokens"]["cache_read_input_tokens"] + r["tokens"]["cache_creation_input_tokens"] for r in rs]
    d = {"n": len(rs), "acc": mean([r["correct"] for r in rs]), "wall_med": med([r["wall_s"] for r in rs]), "wall_mean": mean([r["wall_s"] for r in rs]),
         "model_s_mean": mean([r["model_s"] for r in rs]), "tool_s_mean": mean([r["tool_s"] for r in rs]),
         "rounds_mean": mean([r["rounds"] for r in rs]), "calls_mean": mean([r["n_calls"] for r in rs]),
         "multi_turn_share": mean([1 if r["multi_call_turns"] else 0 for r in rs]),
         "out_tok_mean": mean([r["tokens"]["output_tokens"] for r in rs]), "in_tok_mean": mean(tin),
         "cost_mean": round(sum(r["cost"] for r in rs)/len(rs), 5), "bad_calls": sum(r["bad_calls"] for r in rs)}
    out["by"]["|".join(k)] = d
    print(f"{k[0]:7s} {k[1]:9s} {k[2]:6s} {d['n']:3d} {d['acc']:5.2f} {d['wall_med']:8.1f} {d['wall_mean']:9.1f} {d['rounds_mean']:6.2f} {d['calls_mean']:5.1f} {d['multi_turn_share']*100:6.0f} {d['out_tok_mean']:7.0f} {d['in_tok_mean']:7.0f} {d['cost_mean']:8.5f} {d['bad_calls']:4d}")
t = defaultdict(list)
for r in R:
    t[(M(r), r["task"], r["arm"])].append(r)
print("\nper task: median wall (s) default / serial / loop / prompted / split, rounds default vs ideal")
for m in sorted({M(r) for r in R}):
    for task in sorted({r["task"] for r in R}):
        row = {a: med([r["wall_s"] for r in t[(m, task, a)]]) for a in ["default", "serial", "loop", "prompted", "split"]}
        rd = mean([r["rounds"] for r in t[(m, task, "default")]])
        ideal = next((r["ideal_rounds"] for r in R if r["task"] == task), None)
        out["by_task"][f"{m}|{task}"] = {**row, "rounds_default": rd, "ideal_rounds": ideal,
                                         "rounds_serial": mean([r["rounds"] for r in t[(m, task, "serial")]])}
        print(f"{m:7s} {task:13s} " + " ".join(f"{(row[a] if row[a] is not None else float('nan')):6.1f}" for a in row) + f"   rounds {rd} / ideal {ideal}")
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
