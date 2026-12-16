"""EP069 analysis: per model x arm accuracy, tokens, cost, calls, time; per question; deprecated-table use. -> stdout + summary.json"""
import json, os, statistics as st, sys
from collections import defaultdict
H = os.path.dirname(os.path.abspath(__file__))
rows = []
PRE = sys.argv[1] if len(sys.argv) > 1 else "results"
for f in (f"{PRE}_haiku.jsonl", f"{PRE}_sonnet.jsonl", f"{PRE}_opus.jsonl"):
    p = os.path.join(H, f)
    if os.path.exists(p):
        rows += [json.loads(l) for l in open(p)]
sys.path.insert(0, H)
def _num(v):
    try: return float(v)
    except (TypeError, ValueError): return None
def _eq(a, b):
    fa, fb = _num(a), _num(b)
    if fa is not None and fb is not None:
        # a share may come back as a fraction or as a percent (0.1776 vs 17.76): both count
        return any(abs(fa * k - fb) <= max(0.011 * k, 0.005 * abs(fb)) for k in (1, 0.01)) if abs(fb) < 1 else abs(fa - fb) <= max(0.011, 0.005 * abs(fb))
    return str(a).strip().lower() == str(b).strip().lower()
def _correct(res, exp):
    if res is None or len(res) != len(exp): return False
    used = set()
    for er in exp:
        hit = next((i for i, r in enumerate(res) if i not in used and all(any(_eq(v, e) for v in r) for e in er)), None)
        if hit is None: return False
        used.add(hit)
    return True
for r in rows:
    r["correct_strict"] = r["correct"]
    if not r["correct"] and r["result"] is not None and len(r["result"]) < 5:
        r["correct"] = _correct(r["result"], r["expected"])
print("re-scored (percent vs fraction):", sum(r["correct"] != r["correct_strict"] for r in rows))
ARMS = ["explore", "full", "search", "map"]
M = lambda m: m.split("-")[1]
g = defaultdict(list)
for r in rows:
    g[(M(r["model"]), r["arm"])].append(r)
summ = {}
print(f"{'model':7s} {'arm':8s} {'n':>3s} {'correct':>8s} {'in_tok med':>10s} {'in_tok mean':>11s} {'out mean':>8s} {'$ mean':>8s} {'calls':>5s} {'secs':>5s} dep")
for (m, a), rs in sorted(g.items(), key=lambda x: (x[0][0], ARMS.index(x[0][1]))):
    n = len(rs); c = sum(r["correct"] for r in rs)
    it = [r["input_total"] for r in rs]; ot = [r["tokens"]["output_tokens"] for r in rs]
    d = {"n": n, "correct": c, "acc": round(c / n, 3), "in_med": int(st.median(it)), "in_mean": int(st.mean(it)), "out_mean": int(st.mean(ot)),
         "tok_mean": int(st.mean([i + o for i, o in zip(it, ot)])),
         "cost_mean": round(st.mean(r["cost"] for r in rs), 5), "cost_sum": round(sum(r["cost"] for r in rs), 4),
         "calls_mean": round(st.mean(r["n_calls"] for r in rs), 2), "calls_max": max(r["n_calls"] for r in rs),
         "secs_mean": round(st.mean(r["wall_s"] for r in rs), 1), "dep_runs": sum(bool(r["deprecated_used"]) for r in rs),
         "unanswered": sum(not r["answered"] for r in rs),
         "wrong": [(r["qid"], r["rep"], r["deprecated_used"]) for r in rs if not r["correct"]]}
    summ[f"{m}/{a}"] = d
    print(f"{m:7s} {a:8s} {n:3d} {c:3d}/{n:<4d} {d['in_med']:10d} {d['in_mean']:11d} {d['out_mean']:8d} {d['cost_mean']:8.4f} {d['calls_mean']:5.1f} {d['secs_mean']:5.1f} {d['dep_runs']}")
print()
for k, d in summ.items():
    if d["wrong"]:
        print(k, "wrong:", d["wrong"])
print()
# per question, tokens by arm (all models pooled per model)
for m in sorted({k[0] for k in g}):
    print(f"== {m}: correct per question (explore/full/search/map) and median input tokens")
    for q in sorted({r["qid"] for r in rows}):
        line = []
        for a in ARMS:
            rs = [r for r in g[(m, a)] if r["qid"] == q]
            if rs:
                line.append(f"{sum(r['correct'] for r in rs)}/{len(rs)} {int(st.median(r['input_total'] for r in rs)):>7d}")
        print(" ", q, " | ".join(line))
# savings vs full and vs explore
print()
for m in sorted({k[0] for k in g}):
    s = {a: summ.get(f"{m}/{a}") for a in ARMS}
    s = {a: v for a, v in s.items() if v}
    if True:
        for base in ("full", "explore"):
            for a in ARMS:
                if a != base and a in s and base in s:
                    print(f"{m}: {a} vs {base}: tokens {100 * (1 - s[a]['tok_mean'] / s[base]['tok_mean']):+.0f}% fewer, cost {100 * (1 - s[a]['cost_mean'] / s[base]['cost_mean']):+.0f}% less")
json.dump(summ, open(os.path.join(H, "summary.json" if PRE == "results" else f"summary_{PRE}.json"), "w"), indent=1)
print("total spend $", round(sum(r["cost"] for r in rows), 3), "runs", len(rows))
