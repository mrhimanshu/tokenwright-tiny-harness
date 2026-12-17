"""Show the first mistake of each failed run: instruction, model's line, correct moves."""
import json, sys
from world import make_task, parse, OBJ
F = sys.argv[1] if len(sys.argv) > 1 else "results.jsonl"
for l in open(F):
    r = json.loads(l)
    if not r["first_error"]: continue
    t = make_task(r["seed"], r["N"]); k = r["first_error"]
    mv = {}
    for rep in r["replies"]:
        for a, b in parse(rep).items(): mv.setdefault(a, b)
    prev = t["start"] if k == 1 else t["steps"][k - 2]["after"]
    want = [(o, l2) for o, l2 in t["steps"][k - 1]["after"].items() if prev[o] != l2]
    print(f"{r['model'][7:]:11s} {r['arm']:7s} s{r['seed']} step {k} [{t['steps'][k-1]['kind']}] {t['steps'][k-1]['text']}\n      model: {mv.get(k)}\n      right: {want}")
