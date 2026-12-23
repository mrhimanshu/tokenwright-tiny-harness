import json, os, statistics as st, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ["h55", "s55", "s56", "o55", "o56"]
def load(fn):
    p = os.path.join(HERE, fn)
    if not os.path.exists(p): return []
    seen = {}
    for l in open(p):
        r = json.loads(l); seen.setdefault(r["tag"], r)   # first copy wins
    return list(seen.values())
out = {}
for room, fn in [("small", "results.jsonl"), ("big", "results_big.jsonl")]:
    R = load(fn); out[room] = {}
    for a in ARMS:
        rs = [r for r in R if r["tag"].startswith(a + "_")]
        if not rs: continue
        lab = collections.Counter(v["label"] for r in rs for v in r["fields"].values())
        out[room][a] = dict(
            runs=len(rs), fields_ok=sum(r["n_correct"] for r in rs), fields=4 * len(rs),
            perfect=sum(r["n_correct"] == 4 and r["disc_found"] and r["n_false_disc"] == 0 for r in rs),
            disc_found=sum(r["disc_found"] for r in rs), false_claims=sum(r["n_false"] for r in rs),
            false_disc=sum(r["n_false_disc"] for r in rs), labels=dict(lab),
            exhibit_read=sum(r["read_exhibit_page"] for r in rs),
            files_mean=round(st.mean(r["n_files"] for r in rs), 1), pages_mean=round(st.mean(r["pages_read"] for r in rs), 1),
            turns_mean=round(st.mean(r["turns"] for r in rs), 1), calls_mean=round(st.mean(r["n_calls"] for r in rs), 1),
            out_tok_mean=round(st.mean(r["usage"]["out"] for r in rs)),
            cost_mean=round(st.mean(r["cost"] for r in rs), 4), cost_total=round(sum(r["cost"] for r in rs), 3),
            secs_median=round(st.median(r["secs"] for r in rs), 1),
            sources_ok=sum(r["sources_ok"] for r in rs),
            fails=[dict(tag=r["tag"], fields={k: v["label"] for k, v in r["fields"].items() if v["label"] != "correct"},
                        false_disc=[(d.get("file"), d.get("term")) for d in r["discrepancies"] if not d["ok"]], disc=r["disc_found"], exhibit=r["read_exhibit_page"])
                   for r in rs if not (r["n_correct"] == 4 and r["disc_found"] and r["n_false_disc"] == 0)])
out["cost_total"] = round(sum(v["cost_total"] for room in ("small", "big") for v in out[room].values()), 2)
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
for room in ("small", "big"):
    print(f"== {room} room")
    print(f"{'arm':5s} {'runs':>4s} {'fields':>8s} {'perfect':>7s} {'disc':>5s} {'false':>5s} {'exhib':>5s} {'files':>6s} {'pages':>6s} {'turns':>5s} {'outtok':>7s} {'$/run':>7s} {'sec':>5s}")
    for a, v in out[room].items():
        print(f"{a:5s} {v['runs']:4d} {v['fields_ok']:4d}/{v['fields']:<3d} {v['perfect']:7d} {v['disc_found']:5d} {v['false_claims']:5d} {v['exhibit_read']:5d} {v['files_mean']:6.1f} {v['pages_mean']:6.1f} {v['turns_mean']:5.1f} {v['out_tok_mean']:7d} {v['cost_mean']:7.3f} {v['secs_median']:5.0f}")
        for f in v["fails"]: print("     ", f)
print("total $", out["cost_total"])
