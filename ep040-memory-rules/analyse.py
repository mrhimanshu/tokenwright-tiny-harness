"""Summarise EP040 results -> summary.json + analyse.txt (merges into an existing summary.json)."""
import json, random, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
judge = sys.argv[1] if len(sys.argv) > 1 else "haiku"
J = [json.loads(l) for l in open(HERE / f"judged_{judge}.jsonl")]
R = {(r["model"], r["arm"], r["id"], r["rep"]): r for r in map(json.loads, open(HERE / "results.jsonl"))}
C = {r["id"]: r for r in map(json.loads, open(HERE / "contexts.jsonl"))}
ARMS = ["none", "rag3", "rag3_rules", "bridge", "bridge_rules", "full", "full_generic", "full_rules", "rules_only"]
lines = []
P = lambda *a: lines.append(" ".join(str(x) for x in a))


def boot(xs, n=2000):
    rnd = random.Random(1); m = []
    for _ in range(n):
        s = [rnd.choice(xs) for _ in xs]; m.append(sum(s) / len(s))
    m.sort(); return m[int(.025 * n)], m[int(.975 * n)]


summ = {}
for model in sorted({j["model"] for j in J}):
    P(f"\n=== reader {model}, judge {judge} ===")
    P(f"{'arm':<14}{'corpus':<13}{'pass':>12}{'%':>7}{'95% CI':>15}{'mem chars':>11}{'in tok':>8}{'out tok':>8}")
    for arm in ARMS:
        for corpus in ("ra_positive", "ra_negative", "both"):
            rows = [j for j in J if j["model"] == model and j["arm"] == arm and (corpus == "both" or j["corpus"] == corpus)]
            if not rows: continue
            per = [j["n_applied"] / (j["n_applied"] + j["n_violated"]) for j in rows if j["n_applied"] + j["n_violated"]]
            a = sum(j["n_applied"] for j in rows); v = sum(j["n_violated"] for j in rows)
            rr = [R[(j["model"], j["arm"], j["id"], j["rep"])] for j in rows]
            mc = sum(r["memory_chars"] for r in rr) / len(rr); it = sum(r["in"] for r in rr) / len(rr); ot = sum(r["out"] for r in rr) / len(rr)
            lo, hi = boot(per) if per else (0, 0)
            P(f"{arm:<14}{corpus:<13}{a:>5}/{a+v:<6}{100*a/max(a+v,1):>6.1f}  [{100*lo:4.1f},{100*hi:5.1f}]{mc:>11.0f}{it:>8.0f}{ot:>8.0f}")
            summ.setdefault(model, {}).setdefault(arm, {})[corpus] = {"applied": a, "violated": v, "pct": round(100 * a / max(a + v, 1), 1),
                "ci": [round(100 * lo, 1), round(100 * hi, 1)], "mem_chars": round(mc), "in_tok": round(it), "out_tok": round(ot), "n": len(rows)}
    # rag: split by whether retrieval found the rule session
    for arm in ("rag3", "rag3_rules"):
        for hit in (True, False):
            rows = [j for j in J if j["model"] == model and j["arm"] == arm and C[j["id"]]["rag_has_rule"] == hit]
            a = sum(j["n_applied"] for j in rows); v = sum(j["n_violated"] for j in rows)
            if a + v:
                P(f"  {arm} rule_retrieved={hit}: {a}/{a+v} = {100*a/(a+v):.1f}%")
                summ.setdefault(model, {}).setdefault(arm, {})["hit" if hit else "miss"] = {"applied": a, "violated": v, "pct": round(100 * a / (a + v), 1)}
    # per-scenario: scenarios where full fails often
    fails = defaultdict(lambda: [0, 0])
    for j in J:
        if j["model"] == model and j["arm"] == "full":
            fails[j["id"]][0] += j["n_violated"]; fails[j["id"]][1] += j["n_applied"] + j["n_violated"]
    worst = sorted(fails.items(), key=lambda kv: -kv[1][0])[:8]
    P("  full: most-missed scenarios", [(k, f"{v[0]}/{v[1]} missed") for k, v in worst])
    summ.setdefault(model, {})["full_worst"] = [[k, v[0], v[1]] for k, v in worst]

hit = sum(c["rag_has_rule"] for c in C.values())
P(f"\nBM25 top-3 retrieved the rule session in {hit}/{len(C)} scenarios")
P("rules extracted (full history): mean", round(sum(len(c["rules_full"]) for c in C.values()) / len(C), 2),
  "| empty:", sum(not c["rules_full"] for c in C.values()), "| rag3 empty:", sum(not c["rules_rag"] for c in C.values()))
cost_ans = sum(r["cost"] for r in R.values()); cost_j = sum(j["cost"] for j in J); cost_x = sum(c["cost"] for c in C.values())
P(f"cost: answers ${cost_ans:.2f}  judge ${cost_j:.2f}  extraction ${cost_x:.2f}")

sp = HERE / "summary.json"
old = json.loads(sp.read_text()) if sp.exists() else {}
old.setdefault("by_judge", {})[judge] = summ
old["bm25_hit"] = [hit, len(C)]
old["cost"] = {"answers": round(cost_ans, 2), "judge_" + judge: round(cost_j, 2), "extract": round(cost_x, 2)}
sp.write_text(json.dumps(old, indent=1))
(HERE / f"analyse_{judge}.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
