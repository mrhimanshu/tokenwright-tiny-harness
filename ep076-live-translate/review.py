import json
from score import score
R = [json.loads(l) for l in open("results.jsonl")]
C = {(d["model"], d["item"], d["lang"], d["rep"]): d for d in map(json.loads, open("confirm.jsonl"))}
loc, fail = [], []
for r in R:
    s = score(r["item"], r["back"], r["lang"])
    if s["ok"]: continue
    c = C.get((r["model"], r["item"], r["lang"], r["rep"]))
    so = score(r["item"], c["opus_back"], r["lang"]) if c else None
    key = f'{r["model"][7:12]} {r["item"]} {r["lang"]} r{r["rep"]}'
    if s["local"]: loc.append(key + " | " + r["back"][:110].replace("\n", " ")); continue
    if so and (so["ok"] or so["local"]): tag = "OPUS-OK" + ("(local)" if so["local"] else "")
    else: tag = "BOTH-FAIL"
    fail.append(f'{key} [{tag}] S: {r["back"][:150]!r}\n      O: {(c or {}).get("opus_back","")[:150]!r}')
print("LOCAL CLOCK", len(loc)); print("\n".join(loc)); print("\nFAILURES", len(fail)); print("\n".join(fail))
