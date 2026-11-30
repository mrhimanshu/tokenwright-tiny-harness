"""EP042: summarise results.jsonl (+ extract_*.jsonl if present) -> summary.json and a printout."""
import collections, json, random, statistics as st
from pathlib import Path

HERE = Path(__file__).parent
rs = [json.loads(l) for l in open(HERE / "results.jsonl")]
EP41 = json.load(open(HERE.parent.parent / "EP041-thinking-off" / "lab" / "summary.json"))
SIZES = {"q2_k": 752880160, "q4_k_m": 1117320736, "q8_0": 1894532128}
SETS = ["sst2", "banking77", "anli"]
labels = {s: json.load(open(HERE / "data" / f"{s}_labels.json")) for s in SETS}


def ci(oks, it=2000):
    rng = random.Random(1); n = len(oks)
    bs = sorted(sum(rng.choice(oks) for _ in range(n)) / n * 100 for _ in range(it))
    return [round(bs[int(.025 * it)], 1), round(bs[int(.975 * it)], 1)]


def pct(x, q):
    x = sorted(x); return x[min(len(x) - 1, int(q * len(x)))]


S = {}
for q in SIZES:
    S[q] = {"size_mb": round(SIZES[q] / 1e6)}
    for s in SETS + ["all"]:
        v = [r for r in rs if r["quant"] == q and (s == "all" or r["set"] == s)]
        oks = [r["ok"] for r in v]
        reps = [round(100 * st.mean([r["ok"] for r in v if r["rep"] == k]), 1) for k in range(3)]
        invented = [r for r in v if r["pred"] is None]
        notexact = [r for r in v if not r["exact"]]
        by = collections.defaultdict(set)
        for r in v:
            by[r["id"]].add(r["pred"])
        S[q][s] = {"n": len(v), "acc": round(100 * st.mean(oks), 1), "ci": ci(oks), "reps": reps,
                   "invented": len(invented), "invented_pct": round(100 * len(invented) / len(v), 1),
                   "not_exact": len(notexact), "consistent_pct": round(100 * sum(len(x) == 1 for x in by.values()) / len(by), 1),
                   "med_s": round(st.median(r["sec"] for r in v), 2), "p90_s": round(pct([r["sec"] for r in v], .9), 2),
                   "mean_s": round(st.mean(r["sec"] for r in v), 2), "in_tok": round(st.mean(r["in"] for r in v)), "out_tok": round(st.mean(r["out"] for r in v), 1)}
        if s == "anli":
            preds = collections.Counter(r["pred"] for r in v)
            S[q][s]["pred_share"] = {k: round(100 * c / len(v), 1) for k, c in preds.items()}
    S[q]["invented_examples"] = collections.Counter(r["raw"] for r in rs if r["quant"] == q and r["pred"] is None).most_common(12)
# Haiku 5.5 from EP041 (same items, same prompt)
S["haiku_default"] = {s: {k: EP41["haiku_med"][s][k] for k in ("acc", "ci", "med_s", "usd_per_1k")} for s in SETS + ["all"]}
S["haiku_off"] = {s: {k: EP41["haiku_off"][s][k] for k in ("acc", "ci", "med_s", "usd_per_1k")} for s in SETS + ["all"]}
# gold share in ANLI sample (for the "always neutral" baseline)
gold = collections.Counter(json.loads(l)["gold"] for l in open(HERE / "data" / "anli.jsonl"))
S["anli_gold_share"] = dict(gold)
S["sst2_gold_share"] = dict(collections.Counter(json.loads(l)["gold"] for l in open(HERE / "data" / "sst2.jsonl")))
# paired: q4 vs q8 item-level agreement on rep 0
p = collections.defaultdict(dict)
for r in rs:
    p[(r["id"], r["rep"])][r["quant"]] = r["pred"]
S["agree_q4_q8_pct"] = round(100 * st.mean(x["q4_k_m"] == x["q8_0"] for x in p.values()), 1)
S["agree_q2_q8_pct"] = round(100 * st.mean(x["q2_k"] == x["q8_0"] for x in p.values()), 1)

for f, key in [("extract_results.jsonl", "extract_local"), ("extract_haiku.jsonl", "extract_haiku")]:
    fp = HERE / f
    if not fp.exists():
        continue
    xs = [json.loads(l) for l in open(fp)]
    for arm in sorted({x["arm"] for x in xs}):
        v = [x for x in xs if x["arm"] == arm]
        fields = collections.Counter()
        for x in v:
            for k, ok in x["fields"].items():
                fields[k] += ok
        S.setdefault("extract", {})[arm] = {
            "n": len(v), "valid_pct": round(100 * st.mean(x["valid"] for x in v), 1),
            "all5_pct": round(100 * st.mean(x["all_ok"] for x in v), 1),
            "field_pct": round(100 * sum(x["fields_ok"] for x in v) / (5 * len(v)), 1),
            "per_field_pct": {k: round(100 * c / len(v), 1) for k, c in fields.items()},
            "reps_all5": [round(100 * st.mean(x["all_ok"] for x in v if x["rep"] == k), 1) for k in range(3) if any(x["rep"] == k for x in v)],
            "med_s": round(st.median(x["sec"] for x in v), 2), "usd": round(sum(x["cost"] for x in v), 4),
            "fail_examples": [x["raw"][:160] for x in v if not x["all_ok"]][:6]}
json.dump(S, open(HERE / "summary.json", "w"), indent=1)
for q in SIZES:
    print(q, S[q]["size_mb"], "MB")
    for s in SETS + ["all"]:
        d = S[q][s]
        print(f"  {s:10s} acc {d['acc']:5} {d['ci']} reps {d['reps']} invented {d['invented']} ({d['invented_pct']}%) cons {d['consistent_pct']} med {d['med_s']}s p90 {d['p90_s']} in {d['in_tok']}")
    print("  invented:", S[q]["invented_examples"][:8])
for h in ("haiku_default", "haiku_off"):
    print(h, {s: S[h][s]["acc"] for s in SETS + ["all"]})
print("anli preds", {q: S[q]["anli"]["pred_share"] for q in SIZES}, "gold", S["anli_gold_share"], "sst2 gold", S["sst2_gold_share"])
print("agree q4/q8", S["agree_q4_q8_pct"], "q2/q8", S["agree_q2_q8_pct"])
for a, d in S.get("extract", {}).items():
    print("extract", a, {k: d[k] for k in ("n", "valid_pct", "all5_pct", "field_pct", "per_field_pct", "reps_all5", "med_s", "usd")})
    for e in d["fail_examples"][:3]:
        print("     ", e.replace("\n", " "))
