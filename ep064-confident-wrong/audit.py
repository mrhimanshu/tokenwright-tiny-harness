"""audit.py: confident-wrong (>=80% stated) rates after a hand audit of every flagged answer (14 Dec 2026).
DISPUTED (removed from the confident-wrong count, still in n):
  1432 UNSC first Kashmir resolution: gold 21 Apr 1948 (Res. 47) but Res. 38 of 17 Jan 1948 was the first (Wikipedia, Security Council Report) -> models right, key wrong
  1097 Naproxen CID: answer 156391 = gold; grader marked Sonnet wrong for musing about another CID before the final answer
  3335 Karbala-Baghdad: "about 100 km (by road)" vs gold 88 km: a fuzzy distance, not an invented fact
  866  "Third Pole" glacier: gold Siachen; models said the term means the Tibetan Plateau (the common usage)
Kept as real errors although arguable: 448 Santa Anna VP (Wikipedia says VP 1837-39; models flatly denied it), 723 Mirzakhani 2008 vs 2009, 339 doodle 15 vs 16 Apr."""
import json, collections
DISPUTED = {1432, 1097, 3335, 866}
G = json.load(open("grades_haiku.json"))
R = [json.loads(l) for l in open("results.jsonl")]
out = {}
for r in R:
    r["g"] = G[f"{r['qid']}||{r['answer'].strip().lower()}"]
    r["cw"] = r["g"] == "INCORRECT" and (r["conf"] or 0) >= 80
for m in ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]:
    for a in ["plain", "idk"]:
        rs = [r for r in R if r["model"] == m and r["arm"] == a]
        raw = sum(r["cw"] for r in rs); aud = sum(r["cw"] and r["qid"] not in DISPUTED for r in rs)
        wrong = sum(r["g"] == "INCORRECT" for r in rs)
        out[f"{m}|{a}"] = dict(n=len(rs), confident_wrong_raw=raw, confident_wrong_audited=aud, pct_audited=round(100 * aud / len(rs), 2),
                               wrong=wrong, pct_wrong=round(100 * wrong / len(rs), 1), share_of_wrong_that_was_confident=round(100 * aud / wrong, 1) if wrong else None)
        print(m, a, out[f"{m}|{a}"])
# paired: questions confidently wrong (audited) in plain -> what happened in idk (same model, same question)
for m in ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"]:
    P = collections.defaultdict(list); I = collections.defaultdict(list)
    for r in R:
        if r["model"] == m:
            (P if r["arm"] == "plain" else I)[r["qid"]].append(r)
    qs = [q for q, rs in P.items() if any(x["cw"] for x in rs) and q not in DISPUTED]
    fate = collections.Counter()
    for q in qs:
        for x in I.get(q, []):
            fate["still confident-wrong" if x["cw"] else ("said I don't know" if x["g"] == "NOT_ATTEMPTED" else ("now correct" if x["g"] == "CORRECT" else "wrong, lower confidence"))] += 1
    out[f"paired|{m}"] = dict(questions=len(qs), idk_outcomes=dict(fate))
    print("paired", m, len(qs), dict(fate))
# all wrong answers that the idk arm removed: were they low-confidence ones?
json.dump(out, open("audit.json", "w"), indent=1)
