"""EP049: summarise results.jsonl (Bonsai runs), haiku_results.jsonl, think_results.jsonl, sysmon.log -> summary.json + analyse.txt"""
import json, os, statistics as st
H = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: [json.loads(l) for l in open(os.path.join(H, f))] if os.path.exists(os.path.join(H, f)) else []
B, K, T = rd("results.jsonl"), rd("haiku_results.jsonl"), rd("think_results.jsonl")
TASKS = ["t2_slug", "t3_page", "t4_cli", "t5_rename"]
# Haiku 5.5 prices fitted in EP005 ($/MTok): input 0.1, output 0.5, cache read 0.01, cache write 0.125
PR = {"input_tokens": .1, "output_tokens": .5, "cache_read_input_tokens": .01, "cache_creation_input_tokens": .125}
out = []
p = lambda *a: out.append(" ".join(str(x) for x in a))
b_off = [r for r in B if r["think"] == "off"]
bt = [r["wall_s"] for r in b_off]
p(f"Bonsai 2.5 27B PTQ1_0, CPU, thinking off: {sum(r['passed'] for r in b_off)}/{len(b_off)} passed")
if bt:
    p(f"  wall per task: median {st.median(bt)/60:.1f} min, mean {st.mean(bt)/60:.1f}, min {min(bt)/60:.1f}, max {max(bt)/60:.1f}")
    p(f"  turns median {st.median([r['turns'] for r in b_off])}, tool calls total {sum(r['tool_calls'] for r in b_off)}, tool errors {sum(r['tool_errors'] for r in b_off)}")
    p(f"  stops: {sorted(set(r['stop'] for r in b_off))}")
    pp = [t["pp_s"] for r in b_off for t in r["per_turn"] if t["pp_s"] and (t["prompt_n"] or 0) >= 100]
    tg = [t["tg_s"] for r in b_off for t in r["per_turn"] if t["tg_s"] and (t["predicted_n"] or 0) >= 50]
    p(f"  server speeds inside runs: prompt (turns with >=100 new tokens) median {st.median(pp):.2f} tok/s; decode (>=50 tokens) median {st.median(tg):.2f} tok/s")
    p(f"  new prompt tokens per task median {st.median([r['prompt_tokens_new'] for r in b_off])}, output tokens median {st.median([r['output_tokens'] for r in b_off])}")
for t in TASKS:
    rr = [r for r in b_off if r["task"] == t]
    p(f"  {t}: " + ", ".join(f"rep{r['rep']} {'PASS' if r['passed'] else 'FAIL'} {r['wall_s']/60:.1f} min {r['turns']} turns" for r in sorted(rr, key=lambda r: r['rep'])))
kt = [r["wall_s"] for r in K]
cost = [sum(r["tokens"][k] * PR[k] for k in PR) / 1e6 for r in K]
p(f"Claude Haiku 5.5 tiny harness: {sum(r['passed'] for r in K)}/{len(K)} passed, median {st.median(kt):.1f} s, max {max(kt):.1f} s, cost per task median ${st.median(cost):.5f}")
if bt:
    p(f"Ratio median Bonsai / median Haiku: {st.median(bt)/st.median(kt):.0f}x")
for r in T:
    p(f"Thinking {r['effort']} rep{r['rep']}: {r['secs']/60:.1f} min, finish {r['finish']}, {r['predicted_n']} tokens out, reasoning chars {r['reasoning_chars']}, tool calls {r['tool_calls']}")
summ = dict(bonsai_pass=sum(r['passed'] for r in b_off), bonsai_n=len(b_off), bonsai_median_min=round(st.median(bt)/60, 1) if bt else None,
            bonsai_max_min=round(max(bt)/60, 1) if bt else None, haiku_pass=sum(r['passed'] for r in K), haiku_n=len(K),
            haiku_median_s=round(st.median(kt), 1), haiku_cost_median=round(st.median(cost), 5), ratio=round(st.median(bt)/st.median(kt)) if bt else None,
            runs={t: [round(r['wall_s']/60, 1) for r in sorted([x for x in b_off if x['task'] == t], key=lambda r: r['rep'])] for t in TASKS},
            ok={t: [int(r['passed']) for r in sorted([x for x in b_off if x['task'] == t], key=lambda r: r['rep'])] for t in TASKS},
            think=[{k: r[k] for k in ("effort", "rep", "secs", "finish", "predicted_n", "tool_calls")} for r in T])
json.dump(summ, open(os.path.join(H, "summary.json"), "w"), indent=1)
open(os.path.join(H, "analyse.txt"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
