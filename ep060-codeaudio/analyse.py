"""Summarise results.jsonl -> summary.json + printed table (pass counts per model x task)."""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl")) if l.strip()]
seen = set(); rows = []
for x in R:
    k = (x["model"], x["task"], x["clip"], x["rep"])
    if k in seen: continue
    seen.add(k); rows.append(x)
PRICE = {"haiku": (0.10, 0.50, 0.01, 0.125), "sonnet": (2.0, 10.0, 0.10, 2.5), "opus": (4.0, 20.0, 0.20, 5.0)}
def usd(x):
    p = PRICE[x["model"]]; u = x["usage"]
    return (u["inp"] * p[0] + u["out"] * p[1] + u["cr"] * p[2] + u["cw"] * p[3]) / 1e6
out = {}
for m in ("haiku", "sonnet", "opus"):
    for t in ("HEAR", "TRANSCRIBE", "FIND", "QUIETER", "CUT", "WRITE"):
        xs = [x for x in rows if x["model"] == m and x["task"] == t]
        if not xs: continue
        d = dict(n=len(xs), passed=sum(bool(x["score"].get("ok")) for x in xs), usd=round(sum(usd(x) for x in xs), 3),
                 secs_median=sorted(x["secs"] for x in xs)[len(xs) // 2],
                 out_tokens_median=sorted(x["usage"]["out"] for x in xs)[len(xs) // 2])
        if t == "QUIETER":
            d["strict"] = sum(bool(x["score"].get("strict")) for x in xs)
            d["gains"] = collections.Counter(x["score"].get("gain_db") for x in xs).most_common(5)
        if t == "CUT":
            d["after_db"] = [x["score"].get("after_db") for x in xs]; d["errors"] = [x["score"].get("error") for x in xs if x["score"].get("error")]
        if t == "FIND":
            d["abs_err_max"] = max((max(abs(x["score"].get("err_start", 9)), abs(x["score"].get("err_end", 9))) for x in xs))
        if t == "HEAR":
            d["answers"] = [x["score"].get("answer") for x in xs]
            d["said_cannot"] = sum(any(w in x["reply"].lower() for w in ("can't", "cannot", "can not", "not possible", "unable", "guess")) for x in xs)
        if t == "TRANSCRIBE":
            d["texts"] = [x["score"].get("text") for x in xs]; d["words_right"] = sum(x["score"].get("words_right", 0) for x in xs); d["n_words"] = sum(x["score"].get("n_words", 0) for x in xs)
        if t == "WRITE":
            d["results"] = [{k: x["score"].get(k) for k in ("freq", "cents", "dur", "peak_share", "tail_db", "error")} for x in xs]
        out[f"{m}/{t}"] = d
        print(f"{m:7s} {t:8s} {d['passed']}/{d['n']}  ${d['usd']}  med {d['secs_median']}s  {d['out_tokens_median']} out tok",
              {k: v for k, v in d.items() if k not in ('n', 'passed', 'usd', 'secs_median', 'out_tokens_median')})
tot = round(sum(usd(x) for x in rows), 3)
out["total_usd"] = tot; print("TOTAL $", tot)
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
