"""Summarise results*.jsonl -> summary.json + printed tables."""
import json, statistics as st, glob, collections
R = [json.loads(l) for f in sorted(glob.glob("results*.jsonl")) for l in open(f)]
# test_h_expired_removed_from_storage checks cache internals the docstring never specifies (removal on get): unfair, excluded from scoring.
EXCLUDE = {"test_h_expired_removed_from_storage"}
for r in R:
    r["hidden_fails"] = [x for x in r["hidden_fails"] if x not in EXCLUDE]
    if r["hidden_pass"] is not None:
        r["hidden_pass"] = r["hidden_total"] > 0 and not r["hidden_fails"]
    r["ok"] = r["visible_pass"] and (r["hidden_pass"] is not False)
EFF = ["low", "medium", "high", "max"]
med = lambda xs: round(st.median(xs), 2) if xs else None
out = {}
for model in sorted({r["model"] for r in R}):
    print("\n==", model)
    print(f"{'effort':7} {'tier':5} {'n':>3} {'ok':>6} {'hidOK':>7} {'turns':>5} {'failTR':>6} {'out_med':>8} {'out_sum':>8} {'proc_med':>8} {'$/run':>7} {'$/ok':>7} {'secs':>6} {'mxtok':>5} {'think%':>6}")
    for tier in ["all", "easy", "hard"]:
        for e in EFF:
            rs = [r for r in R if r["model"] == model and r["effort"] == e and (tier == "all" or (tier == "easy") == r["task"].startswith("t"))]
            if not rs: continue
            ok = sum(r["ok"] for r in rs)
            hard = [r for r in rs if r["task"].startswith("h")]
            hid = f"{sum(bool(r['hidden_pass']) for r in hard)}/{len(hard)}" if hard else "-"
            outs = [r["tokens"]["output_tokens"] for r in rs]
            proc = [sum(r["tokens"].values()) for r in rs]
            cost = sum(r["cost"] for r in rs)
            calls = sum(r["turns"] for r in rs)
            row = dict(n=len(rs), ok=ok, hidden=hid, turns_med=med([r["turns"] for r in rs]), failed_test_runs_mean=round(st.mean(r["failed_test_runs"] for r in rs), 2),
                       out_med=med(outs), out_mean=round(st.mean(outs)), processed_med=med(proc), cost_per_run=round(cost / len(rs), 5),
                       cost_per_ok=round(cost / ok, 5) if ok else None, secs_med=med([r["secs"] for r in rs]), secs_mean=round(st.mean(r["secs"] for r in rs), 1),
                       max_tokens_stops=sum(r["stop"] == "max_tokens" for r in rs), think_call_pct=round(100 * sum(r["thinking_calls"] for r in rs) / calls),
                       visible_pass_but_hidden_fail=sum(1 for r in hard if r["visible_pass"] and not r["hidden_pass"]))
            out[f"{model}|{e}|{tier}"] = row
            print(f"{e:7} {tier:5} {row['n']:>3} {ok:>3}/{len(rs):<3} {hid:>7} {row['turns_med']:>5} {row['failed_test_runs_mean']:>6} {row['out_med']:>8} {row['out_mean']:>8} {row['processed_med']:>8} {row['cost_per_run']:>7.4f} {(row['cost_per_ok'] or 0):>7.4f} {row['secs_med']:>6} {row['max_tokens_stops']:>5} {row['think_call_pct']:>6}")
    # per task
    print("per task ok (low/medium/high/max) + median output tokens")
    for t in sorted({r["task"] for r in R}):
        cells = []
        for e in EFF:
            rs = [r for r in R if r["model"] == model and r["effort"] == e and r["task"] == t]
            if rs: cells.append(f"{e[:3]} {sum(r['ok'] for r in rs)}/{len(rs)} {med([r['tokens']['output_tokens'] for r in rs])}")
        print(f"  {t:10}", " | ".join(cells))
json.dump(out, open("summary.json", "w"), indent=1)
