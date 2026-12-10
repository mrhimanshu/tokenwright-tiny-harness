"""EP056 analysis: per-case flakiness, the "a case that passed on the last passing run now fails" gate, and a k-repeat fix.
Writes summary.json and prints a report."""
import json, os, random, itertools
import cases as C
CASEMAP = {c["id"]: c for c in C.cases()}
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows, seen = [], set()
for line in open(os.path.join(HERE, "results.jsonl")):
    d = json.loads(line)
    k = (d["model"], d["policy"], d["effort"], d["case"], d["rep"])
    if k in seen:
        continue
    seen.add(k)
    # the business rules (expected answers) are always v1; v2 is the same agent with a "cleaned-up" prompt
    if d["policy"] == "v2":
        d["passed_own_policy"] = d["passed"]
        ea, eamt = C.truth(CASEMAP[d["case"]], "v1")
        d["passed"] = d["action"] == ea and (eamt is None or (isinstance(d["amount"], (int, float)) and abs(d["amount"] - eamt) < 0.005))
    rows.append(d)

R = defaultdict(dict)  # (model,policy) -> rep -> case -> passed
for d in rows:
    R[(d["model"], d["policy"])].setdefault(d["rep"], {})[d["case"]] = d["passed"]
CASES = sorted({d["case"] for d in rows})
S = {"n_rows": len(rows), "cost_total": round(sum(d["cost"] for d in rows), 3), "arms": {}}


def full_reps(arm):
    return sorted(r for r, m in R[arm].items() if len(m) == len(CASES))


def gate_sequence(runs, baseline):
    """CloudWatch-style rule: a run fails if any case that passed on the last passing run now fails."""
    last, verdicts = baseline, []
    for run in runs:
        bad = [c for c in CASES if last[c] and not run[c]]
        verdicts.append(not bad)
        if not bad:
            last = run
    return verdicts


random.seed(56)
for arm in sorted(R):
    reps = full_reps(arm)
    if not reps:
        continue
    runs = [R[arm][r] for r in reps]
    per = {c: sum(run[c] for run in runs) / len(runs) for c in CASES}
    flaky = {c: p for c, p in per.items() if 0 < p < 1}
    always_fail = [c for c, p in per.items() if p == 0]
    run_scores = [sum(run.values()) for run in runs]
    a = dict(reps=len(reps), per_case=per, flaky=flaky, always_fail=always_fail, run_scores=run_scores,
             mean_score=round(sum(run_scores) / len(runs), 2),
             cost=round(sum(d["cost"] for d in rows if (d["model"], d["policy"]) == arm), 4),
             cost_per_run=round(sum(d["cost"] for d in rows if (d["model"], d["policy"]) == arm) / len(reps), 4))
    if arm[1] == "v1" and len(runs) >= 2:
        v = gate_sequence(runs[1:], runs[0])
        a["gate_in_order"] = {"runs": len(v), "failed": v.count(False)}
        # pairwise: any two runs of the same unchanged agent, baseline vs candidate
        pf = [any(x[c] and not y[c] for c in CASES) for x, y in itertools.permutations(runs, 2)]
        a["pairwise_false_fail"] = round(sum(pf) / len(pf), 3)
        # random orderings
        fails = []
        for _ in range(2000):
            o = runs[:]; random.shuffle(o)
            vv = gate_sequence(o[1:], o[0]); fails.append(vv.count(False) / len(vv))
        a["gate_random_order_fail_rate"] = round(sum(fails) / len(fails), 3)
    S["arms"][f"{arm[0]}_{arm[1]}"] = a

# real regression: Haiku v2 (gold window dropped) vs Haiku v1
h1, h2 = ("haiku", "v1"), ("haiku", "v2")
if full_reps(h1) and full_reps(h2):
    r1 = [R[h1][r] for r in full_reps(h1)]
    r2 = [R[h2][r] for r in full_reps(h2)]
    det = [any(x[c] and not y[c] for c in CASES) for x in r1 for y in r2]
    S["regression_single_run"] = {"detect_rate": round(sum(det) / len(det), 3),
                                  "false_fail_rate_same_agent": S["arms"]["haiku_v1"]["pairwise_false_fail"]}
    # which cases does v2 break?
    S["v2_case_drop"] = {c: [round(S["arms"]["haiku_v1"]["per_case"][c], 2), round(S["arms"]["haiku_v2"]["per_case"][c], 2)]
                         for c in CASES if S["arms"]["haiku_v2"]["per_case"][c] < S["arms"]["haiku_v1"]["per_case"][c] - 0.25}

    # fix: run each case k times; flag a case only if it passes at most half of the k candidate runs
    # while it passed >= 80% of the baseline (10 baseline runs, disjoint from candidate runs). Monte Carlo.
    fix = {}
    for k in (1, 3, 5):
        N = 2000
        for _ in range(N):
            idx = list(range(len(r1))); random.shuffle(idx)
            base = [r1[i] for i in idx[:10]]; cand_same = [r1[i] for i in idx[10:10 + k]]
            cand_new = random.sample(r2, k)
            bp = {c: sum(b[c] for b in base) / len(base) for c in CASES}
            def flag(cand, rule):
                if rule == "majority":
                    return any(bp[c] >= 0.8 and sum(x[c] for x in cand) <= k / 2 for c in CASES)
                return any(bp[c] >= 0.8 and sum(x[c] for x in cand) == 0 for c in CASES)
            for rule in ("majority", "all_fail"):
                fix.setdefault(f"k{k}_{rule}", {"fa": 0, "dt": 0})
                fix[f"k{k}_{rule}"]["fa"] += flag(cand_same, rule); fix[f"k{k}_{rule}"]["dt"] += flag(cand_new, rule)
        for rule in ("majority", "all_fail"):
            f = fix[f"k{k}_{rule}"]; fix[f"k{k}_{rule}"] = {"false_alarm": round(f["fa"] / N, 3), "detect": round(f["dt"] / N, 3)}
    S["fix_k_repeats"] = fix

S["v2_scored_against_its_own_prompt"] = {"mean_score": round(sum(d.get("passed_own_policy", False) for d in rows if d["policy"] == "v2") / max(1, len(full_reps(h2))), 2)} if full_reps(h2) else None
json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in S.items() if k != "arms"}, indent=1))
for k, a in S["arms"].items():
    print(k, {x: a[x] for x in a if x != "per_case"})
