"""Score results.jsonl. Per answer: tp = right items, fp = wrong items.
 exact      : answer set == gold set (for unanswerable: said unknown)
 halluc     : answered (not unknown) and gave at least one wrong item (unanswerable: any answer at all)
 abstain    : said unknown on an answerable question
 truth      : fine-grained, NICD-style (accuracy minus hallucination, partial credit): (tp - fp)/|gold| clipped to [-1, 1];
              unknown = 0; unanswerable: unknown = +1, any answer = -1.  Reported x100.
usage: python score.py [results.jsonl] [tag]"""
import json, sys, collections, statistics as st

def norm(x):
    x = x.lower().strip().rstrip(".")
    for p in ("the ",):
        if x.startswith(p): x = x[len(p):]
    return x

def score(d):
    a = d["answer"] or {"items": [], "unknown": True}
    items = {norm(i) for i in a.get("items", []) if i.strip()}
    if d["kind"] == "count" and items and not all(i.isdigit() for i in items):
        items = {str(len(items))}  # listed the companies instead of a number: count them
    unk = a.get("unknown", False) or not items
    gold = {norm(g) for g in d["gold"]}
    if not gold:
        return dict(exact=unk, halluc=not unk, abstain=False, truth=1.0 if unk else -1.0, answered=not unk)
    if unk:
        return dict(exact=False, halluc=False, abstain=True, truth=0.0, answered=False)
    tp, fp = len(items & gold), len(items - gold)
    return dict(exact=items == gold, halluc=fp > 0, abstain=False, truth=max(-1, min(1, (tp - fp) / len(gold))), answered=True)

def main(path="results.jsonl", tag=""):
    rows = [json.loads(l) for l in open(path)]
    out = {}
    groups = collections.defaultdict(list)
    for d in rows:
        s = score(d); d.update(s)
        groups[(d["model"], d["arm"])].append(d)
    for (m, arm), ds in sorted(groups.items()):
        n = len(ds)
        tok = [d["usage"]["in"] + d["usage"]["cache_read"] + d["usage"]["cache_write"] for d in ds]
        cost_in = sum(d["usage"]["in"] + d["usage"]["cache_write"] * 1.25 + d["usage"]["cache_read"] * 0.1 for d in ds)
        r = dict(n=n, exact=round(100 * sum(d["exact"] for d in ds) / n, 1), halluc=round(100 * sum(d["halluc"] for d in ds) / n, 1),
                 abstain=round(100 * sum(d["abstain"] for d in ds) / n, 1), truth=round(100 * st.mean(d["truth"] for d in ds), 1),
                 answered=round(100 * sum(d["answered"] for d in ds) / n, 1),
                 med_calls=st.median(d["calls"] for d in ds), med_prompt_tokens=int(st.median(tok)), med_tool_chars=int(st.median(d["tool_chars"] for d in ds)),
                 by_kind={})
        for k in dict.fromkeys(d["kind"] for d in ds):
            kd = [d for d in ds if d["kind"] == k]
            r["by_kind"][k] = dict(n=len(kd), exact=round(100 * sum(d["exact"] for d in kd) / len(kd), 1),
                                   halluc=round(100 * sum(d["halluc"] for d in kd) / len(kd), 1), truth=round(100 * st.mean(d["truth"] for d in kd), 1))
        # per-rep truth spread
        reps = collections.defaultdict(list)
        for d in ds: reps[d["rep"]].append(d["truth"])
        r["truth_by_rep"] = [round(100 * st.mean(v), 1) for _, v in sorted(reps.items())]
        out[f"{m}|{arm}"] = r
        print(f"{m:18s} {arm:7s} n={n:3d} exact {r['exact']:5.1f}  halluc {r['halluc']:5.1f}  abstain {r['abstain']:5.1f}  TRUTH {r['truth']:6.1f} {r['truth_by_rep']}  calls {r['med_calls']}  tok {r['med_prompt_tokens']}")
        print("    " + "  ".join(f"{k}: ex {v['exact']:.0f} hal {v['halluc']:.0f} tr {v['truth']:.0f}" for k, v in r["by_kind"].items()))
    json.dump(out, open(f"summary{('_' + tag) if tag else ''}.json", "w"), indent=1)

if __name__ == "__main__":
    main(*sys.argv[1:])
