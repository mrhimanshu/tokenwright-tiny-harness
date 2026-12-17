"""Summarise results_*.jsonl -> stdout + summary.json; also word error rate of each transcript vs the spoken text."""
import json, os, re, sys, glob, difflib
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tasks import TASKS
ARMS = ["typed", "dictated_turbo", "dictated_base", "ramble_turbo", "ramble_base", "ramble_hint"]
rows = [json.loads(l) for f in sorted(glob.glob(os.path.join(HERE, "results_*.jsonl"))) for l in open(f)]
seen, R = set(), []
for r in rows:
    k = (r["model"], r["task"], r["arm"], r["rep"])
    if k not in seen:
        seen.add(k); R.append(r)
summ = {}
for model in sorted({r["model"] for r in R}):
    print("\n==", model)
    print(f"{'arm':16s} {'n':>4s} {'strict':>8s} {'lenient':>8s} {'tests':>8s} {'name_ok':>8s} {'$':>7s} {'out_tok':>8s}")
    for a in ARMS:
        x = [r for r in R if r["model"] == model and r["arm"] == a]
        if not x: continue
        n = len(x); s = sum(r["strict"] for r in x); l = sum(r["lenient"] for r in x)
        tp = sum(r["passed"] for r in x); tn = sum(r["n"] for r in x); nm = sum(r["name_ok"] for r in x)
        c = sum(r["cost"] for r in x); ot = sum(r["out_tok"] for r in x) / n
        print(f"{a:16s} {n:4d} {s:4d} {100*s/n:3.0f}% {l:4d} {100*l/n:3.0f}% {100*tp/tn:6.1f}% {nm:4d}/{n:<3d} {c:7.3f} {ot:8.0f}")
        summ[f"{model}|{a}"] = dict(n=n, strict=s, lenient=l, tests_pct=round(100 * tp / tn, 1), name_ok=nm, cost=round(c, 4), out_tok=round(ot))
    print("per task (strict passes per arm):")
    for t in TASKS:
        cells = []
        for a in ARMS:
            x = [r for r in R if r["model"] == model and r["arm"] == a and r["task"] == t["id"]]
            if x: cells.append(f"{a[:8]}={sum(r['strict'] for r in x)}/{len(x)}")
        print(f"  {t['id']:9s}", " ".join(cells))
    print("failures:")
    for r in R:
        if r["model"] == model and not r["strict"]:
            print(f"  {r['task']:9s} {r['arm']:15s} r{r['rep']} {r['passed']}/{r['n']} name_ok={r['name_ok']} alt={r['alt']} res={r['res']} err={r.get('err')}")
print("\ntotal cost", round(sum(r["cost"] for r in R), 3), "runs", len(R))
# transcript word error rate vs the text that was spoken
TR = json.load(open(os.path.join(HERE, "transcripts.json"))); SP = json.load(open(os.path.join(HERE, "spoken.json")))
norm = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower().replace("-", " ")).split()
def wer(ref, hyp):
    a, b = norm(ref), norm(hyp)
    d = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        p, d[0] = d[0], i
        for j in range(1, len(b) + 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (a[i - 1] != b[j - 1]))
    return d[len(b)] / max(1, len(a))
w = defaultdict(list)
for k, v in TR.items():
    tid, style, asr = k.split(":")
    w[(style, asr)].append(wer(SP[f"{tid}:{style}"]["spoken"], v["text"]))
print("\nWER (transcript vs spoken words):")
for k, v in sorted(w.items()):
    print(" ", k, f"{100*sum(v)/len(v):.1f}%  max {100*max(v):.1f}%")
summ["wer"] = {f"{k[0]}|{k[1]}": round(100 * sum(v) / len(v), 1) for k, v in w.items()}
json.dump(summ, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
