"""EP101 analysis -> summary.json + DATA.md"""
import json, statistics as st, collections, os
R0 = [json.loads(l) for l in open("results.jsonl")]
_seen = set(); R = []
for r in R0:  # a kill/restart race ran a few keys twice: keep the first result per key
    k = (r["model"], r["effort"], r["id"], r["rep"])
    if k not in _seen: _seen.add(k); R.append(r)
DUP = len(R0) - len(R); DUP_COST = round(sum(r["cost"] for r in R0) - sum(r["cost"] for r in R), 2)
ITEMS = {i["id"]: i for i in json.load(open("items.json"))}
M = ["claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"]; E = ["low", "medium", "high", "xhigh", "max"]
S = {"n_calls": len(R), "dup_calls": DUP, "total_cost": round(sum(r["cost"] for r in R0), 2), "groups": {}, "levels": {}, "pairs": {}, "stops": {}}
def agg(rs):
    if not rs: return None
    ok = sum(r["ok"] for r in rs)
    return dict(n=len(rs), ok=ok, pct=round(100 * ok / len(rs), 1), med_out=int(st.median(r["out_tok"] for r in rs)), mean_out=int(st.mean(r["out_tok"] for r in rs)),
                med_secs=round(st.median(r["secs"] for r in rs), 1), mean_secs=round(st.mean(r["secs"] for r in rs), 1), cost=round(sum(r["cost"] for r in rs), 3),
                cost_per_ok=round(sum(r["cost"] for r in rs) / ok, 4) if ok else None, capped=sum(r["stop"] == "max_tokens" for r in rs),
                refusals=sum(r["stop"] == "refusal" for r in rs))
for m in M:
    for e in E:
        rs = [r for r in R if r["model"] == m and r["effort"] == e]
        if rs: S["groups"][f"{m}|{e}"] = agg(rs)
        for fam in ("zebra", "mult", "countdown", "sudoku"):
            for L in range(1, 5):
                rr = [r for r in rs if r["family"] == fam and r["level"] == L]
                if rr: S["levels"][f"{m}|{e}|{fam}|{L}"] = agg(rr)
    # paired high vs max on the same item/rep
    by = collections.defaultdict(dict)
    for r in R:
        if r["model"] == m: by[(r["id"], r["rep"])][r["effort"]] = r
    for a, b in (("high", "max"), ("low", "high"), ("low", "max")):
        both = [v for v in by.values() if a in v and b in v]
        if both:
            S["pairs"][f"{m}|{a}|{b}"] = dict(n=len(both), both_ok=sum(v[a]["ok"] and v[b]["ok"] for v in both),
                only_a=[v[a]["id"] for v in both if v[a]["ok"] and not v[b]["ok"]], only_b=[v[b]["id"] for v in both if v[b]["ok"] and not v[a]["ok"]],
                neither=[v[a]["id"] for v in both if not v[a]["ok"] and not v[b]["ok"]],
                tok_ratio_median=round(st.median(v[b]["out_tok"] / max(1, v[a]["out_tok"]) for v in both), 2),
                tok_sum=(sum(v[a]["out_tok"] for v in both), sum(v[b]["out_tok"] for v in both)),
                secs_sum=(round(sum(v[a]["secs"] for v in both)), round(sum(v[b]["secs"] for v in both))),
                cost_sum=(round(sum(v[a]["cost"] for v in both), 3), round(sum(v[b]["cost"] for v in both), 3)))
json.dump(S, open("summary.json", "w"), indent=1)
out = [f"# EP101 DATA: is Claude's max effort ever worth it over high?", "",
       f"{S['n_calls']} single-turn API calls, Claude API ${S['total_cost']:.2f} at list prices (Haiku 5.5 $0.10/$0.50, Sonnet 5.6 $2/$10, Opus 5.6 $4/$20 per M tokens). max_tokens 128,000 (pilot at 64,000 in pilot.jsonl). output_config.effort; adaptive thinking default.", "",
       "## By model and effort (all items)", "| model | effort | n | solved | % | median out tok | mean out tok | median s | cost | $/solved | hit cap | refusals |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for k, g in S["groups"].items():
    m, e = k.split("|"); out.append(f"| {m[7:]} | {e} | {g['n']} | {g['ok']} | {g['pct']} | {g['med_out']:,} | {g['mean_out']:,} | {g['med_secs']} | ${g['cost']:.2f} | {g['cost_per_ok']} | {g['capped']} | {g['refusals']} |")
out += ["", "## Ladder (solved/n, median output tokens)", "| model | family | level | " + " | ".join(E) + " |", "|---|---|---|" + "---|" * len(E)]
keys = sorted({tuple(k.split("|")[i] for i in (0, 2, 3)) for k in S["levels"]}, key=lambda x: (M.index(x[0]), x[1], int(x[2])))
for m, fam, L in keys:
    cells = []
    for e in E:
        g = S["levels"].get(f"{m}|{e}|{fam}|{L}"); cells.append(f"{g['ok']}/{g['n']} · {g['med_out']:,}" if g else "")
    sz = next((i["size"] for i in ITEMS.values() if i["family"] == fam and i["level"] == int(L)), "")
    out.append(f"| {m[7:]} | {fam} | {L} ({sz}) | " + " | ".join(cells) + " |")
out += ["", "## Paired comparisons (same item)"]
for k, p in S["pairs"].items():
    out.append(f"- {k}: n={p['n']}, both solved {p['both_ok']}, only {k.split('|')[1]} {len(p['only_a'])} {p['only_a']}, only {k.split('|')[2]} {len(p['only_b'])} {p['only_b']}, neither {len(p['neither'])}; output tokens {p['tok_sum'][0]:,} vs {p['tok_sum'][1]:,} (median ratio {p['tok_ratio_median']}x); seconds {p['secs_sum'][0]:,} vs {p['secs_sum'][1]:,}; cost ${p['cost_sum'][0]} vs ${p['cost_sum'][1]}")
open("DATA.md", "w").write("\n".join(out) + "\n"); print("\n".join(out))
