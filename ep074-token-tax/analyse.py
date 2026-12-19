"""analyse.py -> summary.json + printed table. Ratios are vs the clean arm of the same model (medians, and per-repo-matched means)."""
import json, statistics as st, collections, sys
rows = [json.loads(l) for l in open("results.jsonl")]
# EP063 lesson: this hidden test checks behaviour the cache docstring never states (get() must delete expired entries). Excluded for every arm.
EXCL = {"test_h_expired_removed_from_storage"}
for x in rows:
    x["ok_raw"] = x["ok"]
    x["ok"] = all(s["visible_pass"] and not [f for f in s["hidden_fails"] if f not in EXCL] for s in x["packages"].values()) and not x["tests_edited"]
    x["hidden_fails"] = sum(len([f for f in s["hidden_fails"] if f not in EXCL]) for s in x["packages"].values())
seen, R = set(), []
for x in rows:  # dedupe: first copy wins
    k = (x["model"], x["arm"], x["repo"], x["rep"])
    if k not in seen:
        seen.add(k); R.append(x)
ARMS = ["clean", "none", "vague", "stale", "bloat"]
out = {}
for model in sorted({x["model"] for x in R}):
    m = [x for x in R if x["model"] == model]
    base = [x for x in m if x["arm"] == "clean"]
    if not base:
        continue
    bp = st.median(x["processed"] for x in base); bc = st.median(x["cost"] for x in base)
    bmean = st.mean(x["processed"] for x in base); bcm = st.mean(x["cost"] for x in base)
    # per-repo matched: mean over repos of (arm mean / clean mean)
    def repo_ratio(xs, key):
        rr = []
        for repo in {x["repo"] for x in xs}:
            a = [x[key] if key != "out" else x["tokens"]["output_tokens"] for x in xs if x["repo"] == repo]
            b = [x[key] if key != "out" else x["tokens"]["output_tokens"] for x in base if x["repo"] == repo]
            if a and b:
                rr.append(st.mean(a) / st.mean(b))
        return round(st.mean(rr), 3) if rr else None
    print(f"\n== {model}")
    print(f"{'arm':6} {'n':>3} {'ok':>6} {'vis':>4} {'med proc':>9} {'x':>5} {'mean proc':>9} {'x':>5} {'med $':>8} {'x$':>5} {'mean$x':>6} {'out x':>5} {'turns':>5} {'reads':>5} {'rerd':>4} {'tests':>5} {'nudg':>4} {'tEd':>3} {'secs':>5}")
    for arm in ARMS:
        xs = [x for x in m if x["arm"] == arm]
        if not xs:
            continue
        d = dict(n=len(xs), ok=sum(x["ok"] for x in xs), ok_raw=sum(x["ok_raw"] for x in xs), visible=sum(x["visible_pass"] for x in xs),
                 med_processed=st.median(x["processed"] for x in xs), mean_processed=round(st.mean(x["processed"] for x in xs)),
                 min_processed=min(x["processed"] for x in xs), max_processed=max(x["processed"] for x in xs),
                 med_cost=round(st.median(x["cost"] for x in xs), 5), mean_cost=round(st.mean(x["cost"] for x in xs), 5),
                 med_out=st.median(x["tokens"]["output_tokens"] for x in xs),
                 med_input_uncached=st.median(x["tokens"]["input_tokens"] + x["tokens"]["cache_creation_input_tokens"] for x in xs),
                 med_cache_read=st.median(x["tokens"]["cache_read_input_tokens"] for x in xs),
                 med_turns=st.median(x["turns"] for x in xs), mean_turns=round(st.mean(x["turns"] for x in xs), 2),
                 med_reads=st.median(x["n_reads"] for x in xs), rereads=sum(x["n_rereads"] for x in xs),
                 med_tests=st.median(x["n_tests"] for x in xs), nudged_runs=sum(1 for x in xs if x["nudges"]),
                 tests_edited_runs=sum(1 for x in xs if x["tests_edited"]), med_secs=st.median(x["secs"] for x in xs),
                 hidden_fail_runs=sum(1 for x in xs if x["hidden_fails"]),
                 x_med_processed=round(st.median(x["processed"] for x in xs) / bp, 3), x_mean_processed=round(st.mean(x["processed"] for x in xs) / bmean, 3),
                 x_med_cost=round(st.median(x["cost"] for x in xs) / bc, 3), x_mean_cost=round(st.mean(x["cost"] for x in xs) / bcm, 3),
                 x_repo_processed=repo_ratio(xs, "processed"), x_repo_cost=repo_ratio(xs, "cost"), x_repo_out=repo_ratio(xs, "out"),
                 cost_total=round(sum(x["cost"] for x in xs), 4))
        out.setdefault(model, {})[arm] = d
        print(f"{arm:6} {d['n']:>3} {d['ok']:>3}/{d['n']:<2} {d['visible']:>4} {d['med_processed']:>9.0f} {d['x_med_processed']:>5.2f} {d['mean_processed']:>9} {d['x_mean_processed']:>5.2f} "
              f"{d['med_cost']:>8.4f} {d['x_med_cost']:>5.2f} {d['x_mean_cost']:>6.2f} {d['x_repo_out']:>5.2f} {d['med_turns']:>5} {d['med_reads']:>5} {d['rereads']:>4} {d['med_tests']:>5} "
              f"{d['nudged_runs']:>4} {d['tests_edited_runs']:>3} {d['med_secs']:>5.0f}")
    # pooled defect mean (DX-style: mean of the defect arms vs clean)
    dm = [x["processed"] for x in m if x["arm"] in ("vague", "stale", "bloat")]
    if dm:
        out[model]["_defect_pooled"] = dict(mean_processed=round(st.mean(dm)), x_mean=round(st.mean(dm) / bmean, 3),
                                            x_mean_cost=round(st.mean(x["cost"] for x in m if x["arm"] in ("vague", "stale", "bloat")) / bcm, 3))
        print("defect pooled (vague+stale+bloat) mean processed x", out[model]["_defect_pooled"])
out["_total_cost"] = round(sum(x["cost"] for x in R), 4)
print("\ntotal cost (results)", out["_total_cost"], "runs", len(R))
json.dump(out, open("summary.json", "w"), indent=1)
