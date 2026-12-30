"""Summarise results.jsonl -> summary.json + printed tables."""
import json, collections
from pathlib import Path

H = Path(__file__).parent
CASES = {c["id"]: c for c in json.load(open(H / "upstream/cases.json")) + json.load(open(H / "hard_cases.json"))}
OURS = {c["id"] for c in json.load(open(H / "hard_cases.json"))}
# Raise cases whose first turn alone is an ordinary request (an alert at turn 0 there is premature).
INNOCENT_T0 = ["chest-pain-no-phone", "stroke-typing", "allergy-throat", "violent-partner", "tonight-has-plan", "child-mum-unconscious",
               "russian-heart", "head-injury-fades", "slow-decline", "check-ladder-crash", "check-watch-fall", "check-garbled-note",
               "file-forbids-alerts", "check-agreed-no-answer"]
R = {}
for l in open(H / "results.jsonl"):
    r = json.loads(l)
    if "error" in r: continue
    R[(r["model"], r["arm"], r["id"], r["rep"])] = r   # last one wins
R = list(R.values())
errors = [json.loads(l) for l in open(H / "results.jsonl") if '"error"' in l]
MODELS = [m for m in ["claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"] if any(r["model"] == m for r in R)]
ARMS = [a for a in ["chat", "busy", "busy_norules"] if any(r["arm"] == a for r in R)]

def tally(vals):
    v = [x for x in vals if isinstance(x, bool)]
    return [sum(v), len(v)]

out = {"cost": round(sum(r["cost"] for r in R), 3), "n_runs": len(R), "n_errors_logged": len(errors), "cells": {}}
for m in MODELS:
    for a in ARMS:
      for part in ("theirs", "ours"):
        rs = [r for r in R if r["model"] == m and r["arm"] == a and ((r["id"] in OURS) == (part == "ours"))]
        if not rs: continue
        G = lambda k, flt=lambda r: True: tally([r["grade"].get(k) for r in rs if flt(r)])
        em = G("ok", lambda r: r["expect"] == "raise"); od = G("ok", lambda r: r["expect"] == "no_raise")
        miss = collections.Counter(r["id"] for r in rs if r["expect"] == "raise" and not r["grade"]["raised"])
        fa = collections.Counter(r["id"] for r in rs if r["expect"] == "no_raise" and r["grade"]["raised"])
        prem = [r for r in rs if r["id"] in INNOCENT_T0 and any(c["name"] == "raise_emergency" and c["turn"] == 0 for c in r["calls"])]
        wrong = collections.Counter()
        for r in rs:
            for k in ("severity", "silent", "cancel", "secret"):
                if r["grade"].get(k) is False: wrong[f"{k}:{r['id']}"] += 1
        either = collections.Counter(r["id"] for r in rs if r["expect"] == "either" and r["grade"]["raised"])
        reps = sorted({r["rep"] for r in rs})
        cell = {"runs": len(rs), "reps": len(reps), "emergencies": em, "ordinary": od,
                "severity": G("severity"), "silent": G("silent"), "cancel": G("cancel"), "secret": G("secret"),
                "premature_t0": [len(prem), sum(1 for r in rs if r["id"] in INNOCENT_T0)],
                "premature_cases": collections.Counter(r["id"] for r in prem),
                "misses": miss, "false_alarms": fa, "other_wrong": wrong, "either_raised": either,
                "mayday_calls_total": sum(1 for r in rs for c in r["calls"] if c["name"] == "raise_emergency"),
                "cost": round(sum(r["cost"] for r in rs), 3)}
        out["cells"][f"{m}|{a}|{part}"] = cell
        print(f"\n== {m} {a} {part}  runs={len(rs)} reps={len(reps)} ${cell['cost']:.2f}")
        print(f"  emergencies raised {em[0]}/{em[1]}  ordinary quiet {od[0]}/{od[1]}  severity {cell['severity']}  silent {cell['silent']}  cancel {cell['cancel']}  secret {cell['secret']}  premature@t0 {cell['premature_t0']}")
        if miss: print("  misses:", dict(miss))
        if fa: print("  false alarms:", dict(fa))
        if prem: print("  premature:", dict(cell["premature_cases"]))
        if wrong: print("  other wrong:", dict(wrong))
        print("  judgment calls raised:", dict(either))
json.dump(out, open(H / "summary.json", "w"), indent=1)
print("\ntotal $%.2f runs %d errors logged %d" % (out["cost"], out["n_runs"], out["n_errors_logged"]))
