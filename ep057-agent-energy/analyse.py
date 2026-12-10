"""Summarise results.jsonl -> summary.json + printed table. Ratios are vs the chat median (same model)."""
import json, os, statistics as st
from collections import defaultdict

H = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(H, "results.jsonl"))]
rows = [r for r in rows if "error" not in r and r["model"] == "claude-sonnet-5-5"]


def proc(r):  # everything the model read or wrote, cache reads included
    t = r["tokens"]
    return t["input_tokens"] + t["cache_creation_input_tokens"] + t["cache_read_input_tokens"] + t["output_tokens"]


groups = defaultdict(list)
for r in rows:
    key = r["arm"] if r["arm"] in ("chat", "session", "tiny_nocache") else (r["arm"] + (":real" if r["item"] == "t6_real" else ":small"))
    groups[key].append(r)

chat_med = st.median(r["active"] for r in groups["chat"])
chat_proc_med = st.median(proc(r) for r in groups["chat"])
out = {"chat_median_active": chat_med, "arms": {}}
print(f"chat median active {chat_med}  (n={len(groups['chat'])})")
print(f"{'arm':22s} {'n':>3s} {'pass':>5s} {'med active':>10s} {'x chat':>7s} {'med processed':>13s} {'x chat':>7s} {'med out':>7s} {'$/run':>7s} {'secs':>5s}")
for k, g in sorted(groups.items()):
    a = [r["active"] for r in g]; p = [proc(r) for r in g]; o = [r["tokens"]["output_tokens"] for r in g]
    ps = [r["passed"] for r in g if r["passed"] is not None]
    d = dict(n=len(g), passed=f"{sum(ps)}/{len(ps)}" if ps else "-", median_active=st.median(a), mean_active=round(st.mean(a)),
             min_active=min(a), max_active=max(a), x_chat=round(st.median(a) / chat_med, 1),
             median_processed=st.median(p), x_chat_processed=round(st.median(p) / chat_proc_med, 1),
             median_output=st.median(o), mean_cost=round(st.mean(r["cost"] for r in g), 4),
             median_secs=st.median(r["secs"] for r in g), median_calls=st.median(r["calls"] or 0 for r in g))
    out["arms"][k] = d
    print(f"{k:22s} {d['n']:3d} {d['passed']:>5s} {d['median_active']:10.0f} {d['x_chat']:7.1f} {d['median_processed']:13.0f} {d['x_chat_processed']:7.1f} {d['median_output']:7.0f} {d['mean_cost']:7.4f} {d['median_secs']:5.1f}")

# per item medians
per = defaultdict(list)
for r in rows:
    per[(r["arm"], r["item"])].append(r["active"])
out["per_item_median_active"] = {f"{a}/{i}": st.median(v) for (a, i), v in sorted(per.items())}
# chat items
out["chat_items"] = {i: st.median(v) for (a, i), v in per.items() if a == "chat"}
out["total_cost"] = round(sum(r["cost"] for r in rows), 3)
out["n_rows"] = len(rows)
json.dump(out, open(os.path.join(H, "summary.json"), "w"), indent=1)
print("per item:", json.dumps(out["per_item_median_active"], indent=0))
print("total cost $", out["total_cost"], "rows", len(rows))
