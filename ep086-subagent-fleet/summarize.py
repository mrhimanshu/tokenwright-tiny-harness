"""Summarise results.jsonl -> summary.json + printed tables.
strict = graded as submitted; lenient = also strips stray XML/markup tags from the answer before grading."""
import json, os, re, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from agent import grade  # noqa

Q = {q["id"]: q for q in json.load(open(os.path.join(HERE, "questions.json")))}
R = [json.loads(l) for l in open(os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else "results.jsonl")) if l.strip()]
ARMS = ["solo_h55", "solo_s55", "solo_o55", "fleet", "fleet_p", "fleet_v"]


def lenient(r):
    a = r["answer"]
    if a is None:
        return False
    a = re.sub(r"</?[a-zA-Z_:]+[^>]*>", "", a)
    return grade(a, Q[r["qid"]])


out = {}
for tier in ["easy", "hard", "all"]:
    out[tier] = {}
    for arm in ARMS:
        rs = [r for r in R if r["arm"] == arm and (tier == "all" or (Q[r["qid"]].get("tier", "easy") == tier))]
        if not rs:
            continue
        d = dict(n=len(rs), ok=sum(r["ok"] for r in rs), ok_lenient=sum(lenient(r) for r in rs),
                 cost_total=round(sum(r["cost"] for r in rs), 4), cost_mean=round(st.mean(r["cost"] for r in rs), 5),
                 cost_lead=round(sum(r["cost_lead"] for r in rs), 4), cost_sub=round(sum(r["cost_sub"] for r in rs), 4),
                 secs_median=round(st.median(r["secs"] for r in rs), 1), secs_mean=round(st.mean(r["secs"] for r in rs), 1),
                 turns_mean=round(st.mean(r["turns"] for r in rs), 2), delegates_mean=round(st.mean(r["delegates"] for r in rs), 2),
                 refused=sum(r["refused"] for r in rs), no_answer=sum(r["answer"] is None for r in rs))
        out[tier][arm] = d
per_q = {}
for qid in Q:
    per_q[qid] = {arm: f'{sum(r["ok"] for r in R if r["arm"] == arm and r["qid"] == qid)}/{sum(1 for r in R if r["arm"] == arm and r["qid"] == qid)}' for arm in ARMS}
out["per_question"] = per_q
out["fails"] = [dict(tag=r["tag"], answer=(r["answer"] or "")[:200], expected=r["expected"], lenient_ok=lenient(r)) for r in R if not r["ok"]]
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
for tier in ["easy", "hard", "all"]:
    print(f"\n== {tier}")
    print(f'{"arm":10} {"n":>3} {"ok":>4} {"len":>4} {"$tot":>8} {"$mean":>8} {"s_med":>6} {"turns":>5} {"deleg":>5}')
    for arm, d in out[tier].items():
        print(f'{arm:10} {d["n"]:3} {d["ok"]:4} {d["ok_lenient"]:4} {d["cost_total"]:8.4f} {d["cost_mean"]:8.5f} {d["secs_median"]:6.1f} {d["turns_mean"]:5.1f} {d["delegates_mean"]:5.2f}')
print("\nper question:")
for qid, d in per_q.items():
    print(f"{qid:12}", "  ".join(f"{a}={v}" for a, v in d.items()))
print("\nfails:")
for f in out["fails"]:
    print(f)
