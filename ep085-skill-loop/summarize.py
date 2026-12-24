"""results.jsonl (test) + loop.jsonl + meta_calls.jsonl + refusal_probe.jsonl -> summary.json + DATA.md"""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: [json.loads(l) for l in open(os.path.join(HERE, f)) if l.strip()] if os.path.exists(os.path.join(HERE, f)) else []
R = rd("results.jsonl"); L = rd("loop.jsonl"); MC = rd("meta_calls.jsonl"); RP = rd("refusal_probe.jsonl")
T = "zprime ic50 hits kinetic qc quadrant percent sb".split()
MN = {"claude-haiku-5-5": "Haiku 5.5", "claude-sonnet-5-5": "Sonnet 5.5", "claude-opus-5-5": "Opus 5.5", "claude-sonnet-5-6": "Sonnet 5.6", "claude-opus-5-6": "Opus 5.6"}
ARMS = ["none", "draft_opus", "opt_opus_e1", "opt_haiku_e1"] + sorted({r["arm"] for r in R if r["arm"].startswith("blind")})
S = dict(test={}, loop={}, meta=[], refusal={}, cost={})
lines = ["# EP085 DATA (lab run 24 Dec 2026, UTC)", ""]
lines += ["## Held-out test (8 task types x 3 reps per cell; new plates never seen in training)", "",
          "| model | arm | correct | skill loaded | refused | mean turns | $ per run |", "|---|---|---|---|---|---|---|"]
g = collections.defaultdict(list)
for r in R:
    if r["split"] == "test":
        g[(r["model"], r["arm"])].append(r)
for m in MN:
    for a in ARMS:
        v = g.get((m, a))
        if not v:
            continue
        ok = sum(x["ok"] for x in v); ld = sum(x["loaded"] for x in v); rf = sum(x.get("refused", False) for x in v)
        c = sum(x["cost"] for x in v) / len(v); tu = sum(x["turns"] for x in v) / len(v)
        per = {t: sum(x["ok"] for x in v if x["task"] == t) for t in T}
        S["test"][f"{MN[m]}|{a}"] = dict(ok=ok, n=len(v), loaded=ld, refused=rf, cost_per_run=round(c, 4), turns=round(tu, 2), per_task=per)
        lines.append(f"| {MN[m]} | {a} | {ok}/{len(v)} | {ld}/{len(v)} | {rf} | {tu:.1f} | {c:.4f} |")
lines += ["", "Per task (correct of 3):", "", "| model | arm | " + " | ".join(T) + " |", "|---|---|" + "---|" * len(T)]
for k, v in S["test"].items():
    m, a = k.split("|")
    lines.append(f"| {m} | {a} | " + " | ".join(str(v["per_task"][t]) for t in T) + " |")
# loop
lines += ["", "## Optimisation loop (agent = Haiku 5.5, 8 train + 8 validation instances x 3 reps)", ""]
gl = collections.defaultdict(list)
for r in L:
    gl[(r["arm"], r["split"])].append(r)
for (a, s), v in sorted(gl.items()):
    S["loop"][f"{a}|{s}"] = dict(ok=sum(x["ok"] for x in v), n=len(v), loaded=sum(x["loaded"] for x in v))
    lines.append(f"- {a} / {s}: {sum(x['ok'] for x in v)}/{len(v)} correct, loaded {sum(x['loaded'] for x in v)}/{len(v)}")
lines += ["", "## Meta-agent calls", ""]
for m in MC:
    if m["kind"] in ("draft", "revise"):
        S["meta"].append(m); lines.append(f"- {m}")
nb = collections.Counter(m["skill"] for m in MC if m["kind"] == "blocked")
lines.append(f"- workspace guard blocked commands: {dict(nb)}")
# refusal probe
if RP:
    lines += ["", "## Refusal probe (first turn, no skill, 24 questions x 3 tries per model; stop_reason == 'refusal')", ""]
    for m in MN:
        v = [r for r in RP if r["model"] == m]
        if not v:
            continue
        c = collections.Counter(r["task"] for r in v if r["stop"] == "refusal")
        S["refusal"][MN[m]] = dict(refused=sum(c.values()), n=len(v), by_task=dict(c))
        lines.append(f"- {MN[m]}: {sum(c.values())}/{len(v)} refused {dict(c)}")
S["cost"] = dict(test=round(sum(r["cost"] for r in R), 2), loop_agents=round(sum(r["cost"] for r in L), 2),
                 meta=round(sum(m.get("cost", 0) for m in MC), 2))
lines += ["", f"## Spend (list prices): test agents ${S['cost']['test']}, loop agents ${S['cost']['loop_agents']}, meta-agents ${S['cost']['meta']}",
          "Pilot runs (v1 package with docs, 'too easy') are in pilot_v1_results.jsonl / results_hint.jsonl / results_docs.jsonl, about $0.5."]
json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
open(os.path.join(HERE, "DATA.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
