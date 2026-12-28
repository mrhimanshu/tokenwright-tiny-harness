"""lab/summary.json + DATA.md from runs/."""
import json, glob, statistics as st
from collections import defaultdict
J = lambda f: json.load(open(f))
S = {"claude": {t: J(f"runs/{t}.summary.json") for t in ["haiku_full_r0", "haiku_full_r1", "haiku_full_r2", "sonnet_s400", "opus_s400"]},
     "tiny": J("runs/tiny_tfidf_full.summary.json"), "analysis": J("runs/analysis.json"), "cascade": J("runs/cascade.json"),
     "grid": J("runs/grid_dev.json"), "baselines": J("tb/contract-clauses/tests/calibration.json")["anchors"]}
cur = defaultdict(list)
for f in glob.glob("runs/tiny_tfidf_s*_f*.summary.json"):
    s = J(f); cur[s["frac"]].append({"seed": s["seed"], "contracts": s["train_contracts"], "f1": s["f1"]})
S["curve"] = {str(k): {"contracts": v[0]["contracts"], "f1s": [round(x["f1"], 4) for x in v], "mean": round(st.mean(x["f1"] for x in v), 4)} for k, v in sorted(cur.items())}
ft = glob.glob("runs/ft_legalbert_s*.summary.json")
S["ft"] = [J(f) for f in ft]
S["api_cost_batch_usd"] = round(sum(v["cost_batch_usd"] for v in S["claude"].values()), 2)
S["api_cost_list_usd"] = round(sum(v["cost_list_usd"] for v in S["claude"].values()), 2)
json.dump(S, open("summary.json", "w"), indent=1)
c = S["claude"]; a = S["analysis"]
L = [f"# EP093 DATA (28 Dec 2026, 22:10-23:40 UTC)", "",
     "TinkerBench contract-clauses (public task, repo commit ecfd46f), hidden test 1,223 items (604 with the clause). Score = the task's own clauses/score.py micro F1. Data rebuilt from the official CUAD v1 zip; sha256 of train/dev/test = the task's data.sha256.", "",
     "## Main table (F1)", "| arm | items | precision | recall | F1 | cost per full pass (1,223 items) |", "|---|---|---|---|---|---|"]
for t in ["haiku_full_r0", "haiku_full_r1", "haiku_full_r2"]:
    v = c[t]; L.append(f"| Claude Haiku 5.5 ({t[-2:]}) | 1223 | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.4f} | ${v['cost_list_usd']:.2f} list / ${v['cost_batch_usd']:.2f} batch |")
for t, n in [("sonnet_s400", "Claude Sonnet 5.6"), ("opus_s400", "Claude Opus 5.6")]:
    v = c[t]; L.append(f"| {n} | 400 (seeded subset) | {v['precision']:.3f} | {v['recall']:.3f} | {v['f1']:.4f} | ${v['cost_list_usd']/400*1223:.2f} list (scaled from 400) |")
t = S["tiny"]
L.append(f"| tiny: TF-IDF 1-2 grams + logistic regression per type, sentence pieces | 1223 | {t['precision']:.3f} | {t['recall']:.3f} | {t['f1']:.4f} | {t['test_s']} s of one CPU core |")
for f in S["ft"]:
    L.append(f"| legal-BERT-small 35M cross-encoder, CPU fine-tune ({f['pairs']} pairs, {f['epochs']} epoch, maxlen {f['maxlen']}) | 1223 | {f['precision']:.3f} | {f['recall']:.3f} | {f['f1']:.4f} | {f['test_s']} s CPU (2 threads), train {f['train_s']} s |")
L += ["", "Same 400 items (precision, recall, F1): " + "; ".join(f"{k} {v}" for k, v in a["s400"].items()), "",
      f"Tiny model: {t['train_contracts']} training contracts (CUAD train minus the 28 dev contracts), {t['train_units']} sentence pieces, {t['features']} features; threshold {t['threshold']} tuned on dev.jsonl (dev F1 {t['dev_f1']:.3f}); fit {t['train_s']} s, data prep {t['prep_s']} s, test {t['test_s']} s ({t['ms_per_item']} ms/item).", "",
      "TinkerBench untrained baselines (their calibration.json, same hidden test): " + ", ".join(f"{k.split('/')[-1]} {v}" for k, v in S["baselines"].items()), "",
      "## Learning curve (tiny model, 3 seeds = random contract subsets)"]
for k, v in S["curve"].items():
    L.append(f"- {v['contracts']} contracts: F1 {v['f1s']} mean {v['mean']}")
L += ["", "## Behaviour (400 items)", "- " + json.dumps(a["false_alarm_s400"]), "", "## Per type F1 (400 items)"]
for k, v in a["per_type_s400"].items():
    L.append(f"- {k}: {v}")
L += ["", "## Cascade (offline; tiny screens, Claude only where the best sentence prob >= gate)"]
for big, v in S["cascade"].items():
    L.append(f"- {big}: alone F1 {v['alone_f1']} ${v['alone_cost_per_1223_usd']}/pass")
    for x in v["cascade"]:
        L.append(f"  - gate {x['gate']}: calls {x['share']:.1%}, F1 {x['f1']}, labelled items skipped {x['labelled_items_skipped']}, ${x['cost_per_1223_usd']}/pass")
g = S["grid"]
L += ["", f"## Real-use grid: every section x 32 types of the 28 dev contracts: {g['items']} pairs, {g['labelled']} with the clause ({g['labelled']/g['items']:.1%})"]
for x in g["gates"]:
    L.append(f"- gate {x['gate']}: sent on {x['pass_share']:.1%} of pairs, keeps {x['labelled_share_kept']:.1%} of labelled pairs")
L += ["", f"API spend: ${S['api_cost_batch_usd']} at batch prices (${S['api_cost_list_usd']} list). Models: claude-haiku-5-5, claude-sonnet-5-6, claude-opus-5-6, Message Batches API, default temperature, no extended thinking, max_tokens 4096 (one Haiku reply per run hit it = unreadable, as the task's rule).",
      "", "Caveats: one task of 20; Sonnet/Opus on a seeded 400-item subset (random.Random(93)); tiny model is not an LLM fine-tune (TinkerBench agents train LoRAs on Tinker); open-model baselines are TinkerBench's numbers; grid saving is a projection from the filter, not a full Opus run."]
open("DATA.md", "w").write("\n".join(L) + "\n")
print("ok", S["api_cost_batch_usd"])
