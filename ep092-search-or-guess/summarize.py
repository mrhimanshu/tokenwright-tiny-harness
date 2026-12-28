"""EP092 summary -> summary.json + summary.txt. Closed-book on 150 questions; context arms on the first 100. Claude closed-book from EP064 (same questions/prompts)."""
import json, os
from collections import Counter, defaultdict
H = os.path.dirname(os.path.abspath(__file__))
E = "/data/projects/Tokenwright/EP064-confident-wrong/lab/"
g = json.load(open(os.path.join(H, "grades_haiku.json"))); g64 = json.load(open(E + "grades_haiku.json"))
Q = [json.loads(l) for l in open(os.path.join(H, "data", "questions.jsonl"))]
q150 = [q["qid"] for q in Q]; q100 = set(q150[:100])
C = {json.loads(l)["qid"]: json.loads(l) for l in open(os.path.join(H, "data", "contexts.jsonl"))}
CQ = {json.loads(l)["qid"]: json.loads(l) for l in open(os.path.join(H, "data", "contexts_q.jsonl"))} if os.path.exists(os.path.join(H, "data", "contexts_q.jsonl")) else {}
rows = []
for l in open(os.path.join(H, "results.jsonl")):
    x = json.loads(l); x["grade"] = g.get(f"{x['qid']}||{x['answer'].strip().lower()}"); x["src"] = "ep092"; rows.append(x)
for l in open(E + "results.jsonl"):
    x = json.loads(l)
    if x["qid"] in set(q150):
        x["grade"] = g64.get(f"{x['qid']}||{x['answer'].strip().lower()}"); x["arm"] = {"plain": "closed"}.get(x["arm"], x["arm"]); x["src"] = "ep064"; rows.append(x)
S = {}
def cell(model, arm, qs):
    xs = [x for x in rows if x["model"] == model and x["arm"] == arm and x["qid"] in qs]
    if not xs: return None
    c = Counter(x["grade"] for x in xs); n = len(xs)
    cw = sum(1 for x in xs if x["grade"] == "INCORRECT" and (x["conf"] or 0) >= 80)
    c100 = sum(1 for x in xs if x["grade"] == "INCORRECT" and (x["conf"] or 0) >= 100)
    return dict(n=n, correct=c["CORRECT"], wrong=c["INCORRECT"], idk=c["NOT_ATTEMPTED"], none=c[None], conf_wrong80=cw, conf_wrong100=c100,
                pct=round(100 * c["CORRECT"] / n, 1), pct_wrong=round(100 * c["INCORRECT"] / n, 1))
for name, qs in (("q150", set(q150)), ("q100", q100)):
    S[name] = {}
    for m in ("gemma", "qwen3", "claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"):
        for a in ("closed", "idk", "search", "gold", "qsearch"):
            v = cell(m, a, qs)
            if v: S[name][f"{m}|{a}"] = v
c100 = [C[q] for q in q150[:100]]
S["retrieval_q100"] = dict(search_hit=sum(c["search_hit"] for c in c100), ans_in_search=sum(c["ans_in_search"] for c in c100), ans_in_gold=sum(c["ans_in_gold"] for c in c100),
                          q_hit=sum(CQ[q]["q_hit"] for q in CQ if q in q100), ans_in_q=sum(CQ[q]["ans_in_q"] for q in CQ if q in q100), n_q=len([q for q in CQ if q in q100]))
c150 = list(C.values())
S["retrieval_q150"] = dict(search_hit=sum(c["search_hit"] for c in c150), ans_in_search=sum(c["ans_in_search"] for c in c150), ans_in_gold=sum(c["ans_in_gold"] for c in c150))
# split by whether the answer was in the pasted text
S["by_answer_in_ctx_q100"] = {}
for m in ("gemma", "qwen3", "claude-haiku-5-5"):
    for a, key in (("search", "ans_in_search"), ("gold", "ans_in_gold")):
        xs = [x for x in rows if x["model"] == m and x["arm"] == a and x["qid"] in q100]
        for flag in (True, False):
            ys = [x for x in xs if C[x["qid"]][key] == flag]
            if ys:
                S["by_answer_in_ctx_q100"][f"{m}|{a}|{'in' if flag else 'notin'}"] = dict(n=len(ys), correct=sum(y["grade"] == "CORRECT" for y in ys),
                    wrong=sum(y["grade"] == "INCORRECT" for y in ys), idk=sum(y["grade"] == "NOT_ATTEMPTED" for y in ys))
loc = [x for x in rows if x["src"] == "ep092" and x["model"] in ("gemma", "qwen3")]
S["local_secs"] = {f"{m}|{a}": round(sorted(x["secs"] for x in loc if x["model"] == m and x["arm"] == a)[len([1 for x in loc if x["model"] == m and x["arm"] == a]) // 2], 2)
                   for m in ("gemma", "qwen3") for a in ("closed", "idk", "search", "gold", "qsearch") if any(x["model"] == m and x["arm"] == a for x in loc)}
hk = [x for x in rows if x["src"] == "ep092" and "haiku" in x["model"]]
S["haiku_cost_usd"] = round(sum(x["usage"]["input_tokens"] * 0.10 + x["usage"]["output_tokens"] * 0.50 for x in hk) / 1e6, 4)
ng = len(json.load(open(os.path.join(H, "grades_haiku.json"))))
S["grades"] = ng
S["api_cost_usd"] = round(S["haiku_cost_usd"] + ng * (350 * 0.10 + 150 * 0.50) / 1e6, 2)  # grading estimated at ~350 in / ~150 out tokens per grade
json.dump(S, open(os.path.join(H, "summary.json"), "w"), indent=1)
with open(os.path.join(H, "summary.txt"), "w") as f:
    for name in ("q150", "q100"):
        f.write(f"== {name}\n")
        for k, v in S[name].items(): f.write(f"{k:28s} {v}\n")
    for k in ("retrieval_q100", "retrieval_q150", "by_answer_in_ctx_q100", "local_secs", "haiku_cost_usd", "grades", "api_cost_usd"): f.write(f"{k}: {json.dumps(S[k])}\n")
print(open(os.path.join(H, "summary.txt")).read())
