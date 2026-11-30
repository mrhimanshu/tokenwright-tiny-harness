"""Summarise EP041 results -> summary.json + analyse.txt"""
import json, random, statistics as st
from collections import defaultdict, Counter
from pathlib import Path

HERE = Path(__file__).parent
R = [json.loads(l) for f in ("results.jsonl", "results_opus.jsonl") for l in open(HERE / f)]
R = [r for r in R if "error" not in r]
ARMS = ["haiku_off", "haiku_low", "haiku_med", "haiku_high", "haiku_med_cap256", "sonnet_off", "sonnet_low", "sonnet_high", "opus_low", "opus_med"]
SETS = ["sst2", "banking77", "anli"]
lines = []
P = lambda *a: lines.append(" ".join(str(x) for x in a))


def boot(xs, n=2000):
    rnd = random.Random(1); m = []
    for _ in range(n):
        s = [rnd.choice(xs) for _ in xs]; m.append(sum(s) / len(s))
    m.sort(); return m[int(.025 * n)], m[int(.975 * n)]


def pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(q * len(xs)))]


summ = {}
P(f"{'arm':<18}{'set':<10}{'n':>5}{'acc%':>7}{'95% CI':>15}{'reps acc':>20}{'out tok':>9}{'med s':>7}{'p90 s':>7}{'$/1k':>8}{'think%':>8}{'empty':>6}{'cut':>5}")
for arm in ARMS:
    for s in SETS + ["all"]:
        rs = [r for r in R if r["arm"] == arm and (s == "all" or r["set"] == s)]
        if not rs:
            continue
        ok = [1.0 if r["ok"] else 0.0 for r in rs]
        lo, hi = boot(ok)
        reps = [round(100 * st.mean([1.0 if r["ok"] else 0 for r in rs if r["rep"] == k]), 1) for k in sorted({r["rep"] for r in rs})]
        out = st.mean(r["out"] for r in rs); secs = [r["sec"] for r in rs]
        c1k = 1000 * st.mean(r["cost"] for r in rs)
        think = 100 * st.mean(1.0 if r["think_blocks"] else 0 for r in rs)
        empty = sum(r["pred"] is None for r in rs); cut = sum(r["stop"] == "max_tokens" for r in rs)
        P(f"{arm:<18}{s:<10}{len(rs):>5}{100*st.mean(ok):>7.1f}  [{100*lo:4.1f},{100*hi:5.1f}]{str(reps):>20}{out:>9.0f}{st.median(secs):>7.2f}{pct(secs,.9):>7.2f}{c1k:>8.3f}{think:>8.1f}{empty:>6}{cut:>5}")
        summ.setdefault(arm, {})[s] = {"n": len(rs), "acc": round(100 * st.mean(ok), 1), "ci": [round(100 * lo, 1), round(100 * hi, 1)], "reps": reps,
                                        "out_tok": round(out, 1), "med_s": round(st.median(secs), 2), "p90_s": round(pct(secs, .9), 2),
                                        "mean_s": round(st.mean(secs), 2), "usd_per_1k": round(c1k, 3), "think_pct": round(think, 1), "empty": empty, "cut": cut}
    P("")

# paired: same item, same rep, off vs default per model (only items in both)
def paired(a, b, s=None):
    A = {(r["id"], r["rep"]): r["ok"] for r in R if r["arm"] == a and (s is None or r["set"] == s)}
    B = {(r["id"], r["rep"]): r["ok"] for r in R if r["arm"] == b and (s is None or r["set"] == s)}
    k = A.keys() & B.keys()
    return sum(A[x] and not B[x] for x in k), sum(B[x] and not A[x] for x in k), len(k)

P("paired wins (a right & b wrong, b right & a wrong, n):")
for a, b in [("haiku_off", "haiku_med"), ("haiku_off", "haiku_high"), ("sonnet_off", "sonnet_high"), ("opus_low", "opus_med"), ("haiku_med_cap256", "haiku_med")]:
    for s in SETS + [None]:
        w = paired(a, b, s); P(f"  {a} vs {b} [{s or 'all'}]: {w}")
        summ.setdefault("paired", {})[f"{a}|{b}|{s or 'all'}"] = w

# consistency: items where all 3 reps agree
P("\nsame answer in all 3 reps (% of items):")
for arm in ARMS:
    g = defaultdict(list)
    for r in R:
        if r["arm"] == arm: g[r["id"]].append(r["pred"])
    full = [v for v in g.values() if len(v) == 3]
    if full:
        c = 100 * sum(len(set(v)) == 1 for v in full) / len(full); P(f"  {arm:<18}{c:5.1f}%  ({len(full)} items)")
        summ.setdefault(arm, {})["consistent_pct"] = round(c, 1)

# cap256 failures
cap = [r for r in R if r["arm"] == "haiku_med_cap256" and (r["stop"] == "max_tokens" or r["pred"] is None)]
P("\ncap256 cut/empty:", len(cap), Counter(r["set"] for r in cap), [r["raw"][:60] for r in cap[:5]])
# off arms: how long are answers (does it 'think out loud' in text?)
for arm in ("haiku_off", "sonnet_off"):
    long_ = [r for r in R if r["arm"] == arm and r["out"] > 40]
    P(f"{arm}: answers > 40 tokens: {len(long_)}", [r["raw"][:80] for r in long_[:3]])
total = sum(r["cost"] for r in R)
P(f"\ncalls {len(R)}  cost ${total:.2f}")
summ["calls"] = len(R); summ["cost"] = round(total, 2)
json.dump(summ, open(HERE / "summary.json", "w"), indent=1)
open(HERE / "analyse.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
