"""Summarise results.jsonl -> DATA.md + summary.json"""
import json, os, statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
R = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
HARD = {"t6_ledger", "t7_logs", "t8_cache", "t9_sweep", "t10_semver"}
g = defaultdict(list)
for r in R:
    g[(r["model"], r["harness"])].append(r)
    g[(r["model"], r["harness"], r["task"])].append(r)
    g[(r["model"], r["harness"], "hard" if r["task"] in HARD else "easy")].append(r)


def tin(r):
    t = r.get("tok", {})
    return t.get("inp", 0) + t.get("cr", 0) + t.get("cw", 0)


def agg(rs):
    ok = [r for r in rs if "error" not in r]
    return {"runs": len(rs), "passed": sum(r["passed"] for r in rs), "errors": len(rs) - len(ok),
            "usd": st.mean(r["usd"] for r in ok) if ok else 0, "usd_total": sum(r.get("usd", 0) for r in ok),
            "in_tok": st.mean(tin(r) for r in ok) if ok else 0, "out_tok": st.mean(r["tok"]["out"] for r in ok) if ok else 0,
            "turns": st.mean((r.get("turns") or 0) for r in ok) if ok else 0, "secs": st.mean(r["secs"] for r in rs),
            "ctx_edits": sum((r.get("context_edits") or 0) for r in ok)}


models = sorted({r["model"] for r in R}, key=lambda m: ["claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5"].index(m))
tasks = sorted({r["task"] for r in R}, key=lambda t: int(t[1:].split("_")[0]))
S = {}
L = ["# EP046 data: Microsoft Freehand 0.1.2 vs Claude Code 2.1.336 (same Claude model, same tasks)", "",
     "Runs on 4–5 Dec 2026 on the Quill cloud box (4 vCPU). Headless, default settings, fresh copy of each task per run, "
     "graded with the original tests restored. Cost = token counts x one price table (both harnesses), "
     "and it matches each tool's own cost report.", "",
     "| model | harness | runs | passed | avg $/task | avg input tok | avg output tok | avg turns | avg secs | context edits |",
     "|---|---|---|---|---|---|---|---|---|---|"]
for m in models:
    for h in ["claude_code", "freehand"]:
        if not g.get((m, h)):
            continue
        a = agg(g[(m, h)]); S[f"{m}|{h}"] = a
        L.append(f"| {m} | {h} | {a['runs']} | {a['passed']}/{a['runs']} | ${a['usd']:.4f} | {a['in_tok']:,.0f} | {a['out_tok']:,.0f} | "
                 f"{a['turns']:.1f} | {a['secs']:.1f} | {a['ctx_edits']} |")
L += ["", "## Ratios (Freehand vs Claude Code)", ""]
for m in models:
    c, f = S.get(f"{m}|claude_code"), S.get(f"{m}|freehand")
    if c and f and c["usd"]:
        S[f"{m}|ratio"] = {"cost": f["usd"] / c["usd"], "in_tok": f["in_tok"] / c["in_tok"], "out_tok": f["out_tok"] / c["out_tok"],
                           "secs": f["secs"] / c["secs"]}
        L.append(f"- {m}: cost {100 * (1 - f['usd'] / c['usd']):+.0f}% cheaper · input tokens {f['in_tok'] / c['in_tok']:.2f}x · "
                 f"output tokens {f['out_tok'] / c['out_tok']:.2f}x · time {f['secs'] / c['secs']:.2f}x · "
                 f"passes {f['passed']}/{f['runs']} vs {c['passed']}/{c['runs']}")
L += ["", "## Easy (EP005 t1–t5) vs hard (t6–t10)", "", "| model | harness | set | passed | avg $/task | avg input tok | avg secs |", "|---|---|---|---|---|---|---|"]
for m in models:
    for h in ["claude_code", "freehand"]:
        for s in ["easy", "hard"]:
            rs = g.get((m, h, s))
            if rs:
                a = agg(rs); S[f"{m}|{h}|{s}"] = a
                L.append(f"| {m} | {h} | {s} | {a['passed']}/{a['runs']} | ${a['usd']:.4f} | {a['in_tok']:,.0f} | {a['secs']:.1f} |")
L += ["", "## Per task (passed, avg $)", "", "| model | harness | " + " | ".join(tasks) + " |", "|---|---|" + "---|" * len(tasks)]
for m in models:
    for h in ["claude_code", "freehand"]:
        cells = []
        for t in tasks:
            rs = g.get((m, h, t))
            if rs:
                a = agg(rs); S[f"{m}|{h}|{t}"] = a
                cells.append(f"{a['passed']}/{a['runs']} ${a['usd']:.4f}")
            else:
                cells.append("–")
        L.append(f"| {m} | {h} | " + " | ".join(cells) + " |")
fails = [r for r in R if not r["passed"]]
L += ["", f"## Failures ({len(fails)})", ""]
for r in fails:
    L.append(f"- {r['model']} {r['harness']} {r['task']} run {r['run']}: failed {r.get('fails')} {r.get('error', '')} · {r.get('result', '')[:200]!r}")
L += ["", f"Total runs: {len(R)} · total API spend: ${sum(r.get('usd', 0) for r in R):.2f}"]
open(os.path.join(HERE, "DATA.md"), "w").write("\n".join(L) + "\n")
json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print("\n".join(L))
