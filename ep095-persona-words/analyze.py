import json, statistics as st, random, sys
from collections import defaultdict, Counter
from score import dat, validate
R = [json.loads(l) for l in open("results.jsonl")]
ARMS = ["solo_none", "solo_best", "solo_worst", "solo_best_closed", "solo_worst_open", "two_none", "two_best", "two_worst", "two_pushback"]
MODELS = [m for m in ["claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"] if any(r["model"] == m for r in R)]
def ci(xs, B=4000, seed=0):
    rnd = random.Random(seed); ms = sorted(st.mean(rnd.choices(xs, k=len(xs))) for _ in range(B)); return ms[int(.025 * B)], ms[int(.975 * B)]
def diff_ci(a, b, B=4000, seed=1):
    rnd = random.Random(seed); ds = sorted(st.mean(rnd.choices(a, k=len(a))) - st.mean(rnd.choices(b, k=len(b))) for _ in range(B)); return ds[int(.025 * B)], ds[int(.975 * B)]
out = {"models": {}, "cost": sum(r["cost"] for r in R), "n_runs": len(R)}
for m in MODELS:
    M = {}; rs = [r for r in R if r["model"] == m]
    for a in ARMS:
        ra = sorted([r for r in rs if r["arm"] == a], key=lambda r: r["rep"])
        sc = [dat(r["final"]) for r in ra]; valid = [s for s in sc if s is not None]
        d = {"n": len(ra), "n_valid": len(valid), "mean": st.mean(valid) if valid else None, "sd": st.stdev(valid) if len(valid) > 1 else None,
             "ci": ci(valid) if valid else None, "restarts": sum(t.get("restart", False) for r in ra for t in r["turns"]),
             "cost": sum(r["cost"] for r in ra), "scores": sc}
        if a.startswith("two"):
            per = [[dat(t["words"]) for t in r["turns"]] for r in ra]
            d["turn_means"] = [st.mean([p[k] for p in per if p[k] is not None]) for k in range(4)]
            # agent repeating a list already in the conversation (same set of words)
            d["repeat_lists"] = sum(1 for r in ra for k, t in enumerate(r["turns"]) if any(set(map(str.lower, t["words"])) == set(map(str.lower, r["turns"][j]["words"])) for j in range(k)))
            d["final_overlap_prev"] = st.mean(len(set(map(str.lower, r["turns"][3]["words"])) & set(map(str.lower, r["turns"][2]["words"]))) for r in ra)
        M[a] = d
    # word homogeneity across solo_none runs
    W = Counter(validate(w) for r in rs if r["arm"] == "solo_none" for w in r["final"])
    M["top_words_solo_none"] = W.most_common(12)
    F = Counter((validate(r["final"][0]) if r["final"] else None) for r in rs if r["arm"] == "solo_none")
    M["first_word_solo_none"] = F.most_common(5)
    Wall = Counter(validate(w) for r in rs for t in r["turns"] for w in t["words"])
    M["distinct_words_all"] = len(Wall); M["top_words_all"] = Wall.most_common(10)
    def v(a): return [s for s in M[a]["scores"] if s is not None]
    M["contrasts"] = {k: (st.mean(v(x)) - st.mean(v(y)), diff_ci(v(x), v(y))) for k, (x, y) in {
        "persona_solo(best-none)": ("solo_best", "solo_none"), "worst_solo(worst-none)": ("solo_worst", "solo_none"),
        "second_agent(two_none-solo_none)": ("two_none", "solo_none"), "persona_two(best-none)": ("two_best", "two_none"),
        "best_vs_worst_two": ("two_best", "two_worst"), "pushback_vs_none": ("two_pushback", "two_none"), "pushback_vs_best": ("two_pushback", "two_best"), "best_closed-best": ("solo_best_closed", "solo_best"), "worst_open-worst": ("solo_worst_open", "solo_worst")}.items()}
    out["models"][m] = M
json.dump(out, open("summary.json", "w"), indent=1, default=str)
for m, M in out["models"].items():
    print("==", m)
    for a in ARMS:
        d = M[a]; print(f"  {a:11s} n={d['n']:2d}/{d['n_valid']:2d} mean={d['mean']:.2f} sd={d['sd']:.2f} ci=({d['ci'][0]:.2f},{d['ci'][1]:.2f}) restarts={d['restarts']} ${d['cost']:.3f}"
              + (f" turns={[round(x,2) for x in d['turn_means']]} repeats={d['repeat_lists']} overlap_prev={d['final_overlap_prev']:.1f}" if 'turn_means' in d else ""))
    for k, (dm, c) in M["contrasts"].items(): print(f"  {k:34s} {dm:+.2f} ({c[0]:+.2f},{c[1]:+.2f})")
    print("  first words:", M["first_word_solo_none"], "\n  top words:", M["top_words_solo_none"][:8], "\n  distinct words all:", M["distinct_words_all"])
print("total cost $%.3f" % out["cost"], "runs", out["n_runs"])
