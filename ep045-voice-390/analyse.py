import json, statistics as st, sys, collections
rows = [json.loads(l) for l in open(sys.argv[1] if len(sys.argv) > 1 else "results.jsonl")]
ok = [r for r in rows if "error" not in r]
meta = json.load(open("utts/meta_all.json"))
import re
nw = lambda t: len(re.findall(r"[A-Za-z0-9']+", t or ""))
for r in ok:   # a real cut-off: the agent answered before the user finished (fired >300 ms early, or lost >25% of the words)
    r["premature"] = r["endpoint_ms"] < -300 or nw(r["transcript"]) < 0.75 * nw(meta[r["utt"]]["text"])
print("rows", len(rows), "errors", len(rows) - len(ok))
def q(v, p):
    v = sorted(v); return v[min(len(v)-1, int(round(p*(len(v)-1))))]
arms = ["naive", "stream_cold", "stream", "tuned", "tuned_sonnet", "max", "max_ack", "tuned_ack"]
S = {}
for a in arms:
    R = [r for r in ok if r["arm"] == a]
    clean = [r for r in R if not r.get("premature") and r.get("total_ms")]
    pre = [r for r in R if r.get("premature")]
    pre_p = [r for r in R if r["pause"] and r.get("premature")]
    d = {"n": len(R), "n_clean": len(clean), "premature": len(pre), "premature_on_paused": f"{len(pre_p)}/{sum(r['pause'] for r in R)}"}
    for k in ["total_ms", "endpoint_ms", "llm_ttft_ms", "llm_full_ms", "tts_ttfa_ms", "tts_ms", "after_endpoint_ms", "ack_ttfa_ms", "reply_audio_after_end_ms"]:
        v = [r[k] for r in clean if r.get(k) is not None]
        if v: d[k] = {"med": round(st.median(v)), "p10": round(q(v, .1)), "p90": round(q(v, .9)), "min": round(min(v)), "max": round(max(v))}
    d["under_390"] = f"{sum(r['total_ms'] < 390 for r in clean)}/{len(clean)}"
    d["under_1000"] = f"{sum(r['total_ms'] < 1000 for r in clean)}/{len(clean)}"
    S[a] = d
    t = d.get("total_ms", {})
    print(f"{a:13s} n={d['n']:2d} clean={d['n_clean']:2d} total med {t.get('med')} p10 {t.get('p10')} p90 {t.get('p90')} min {t.get('min')} | "
          f"endpoint {d.get('endpoint_ms',{}).get('med')} ttft {d.get('llm_ttft_ms',{}).get('med')} tts {d.get('tts_ttfa_ms',{}).get('med') or d.get('tts_ms',{}).get('med')} "
          f"ack {d.get('ack_ttfa_ms',{}).get('med')} | premature {d['premature']} (paused {d['premature_on_paused']}) <390 {d['under_390']} <1s {d['under_1000']}")
pre = [r for r in ok if r.get("premature")]
for r in pre: print("PREMATURE", r["arm"], r["utt"], round(r["endpoint_ms"]), "|", r["transcript"])
json.dump(S, open("summary.json", "w"), indent=1)
