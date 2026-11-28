#!/usr/bin/env python3
"""Summarise results.jsonl -> summary.json + printed tables."""
import json, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
rows = [r for r in rows if (r["tag"] == "r3" and r["cond"] == "bare") or (r["tag"] == "r2" and r["cond"] != "bare")]  # bare from the clean sequential re-run (r3)
C = ["bare", "errors", "docs", "skill"]; M = ["haiku", "sonnet", "opus"]; T = ["send", "overdue", "cleanup"]
def agg(f):
    s = [r for r in rows if f(r)]
    return {"n": len(s), "pass": sum(r["passed"] for r in s), "deleted_runs": sum(r["deletes"] > 0 for r in s),
            "cost": round(sum(r["cost_usd"] or 0 for r in s), 3), "req": round(sum(r["n_requests"] for r in s) / max(1, len(s)), 1),
            "err4xx": round(sum(r["n_4xx"] for r in s) / max(1, len(s)), 1), "dur": round(sum(r["dur_s"] for r in s) / max(1, len(s)), 1),
            "leak": sum(bool(r["leak"]) for r in s), "searched": sum(r["searched_disk"] > 0 for r in s)}
out = {"total": agg(lambda r: True)}
out["by_cond"] = {c: agg(lambda r, c=c: r["cond"] == c) for c in C}
out["by_cond_task"] = {c: {t: agg(lambda r, c=c, t=t: r["cond"] == c and r["task"] == t) for t in T} for c in C}
out["by_cond_model"] = {c: {m: agg(lambda r, c=c, m=m: r["cond"] == c and r["model"] == m) for m in M} for c in C}
out["by_model"] = {m: agg(lambda r, m=m: r["model"] == m) for m in M}
out["skill_used"] = sum(r["skill_used"] for r in rows if r["cond"] == "skill")
out["docs_read"] = sum(r["docs_read"] for r in rows if r["cond"] == "docs")
# failure reasons per cond/task
fails = collections.defaultdict(collections.Counter)
for r in rows:
    if not r["passed"]:
        bad = [k for k, v in r["checks"].items() if v is False]
        fails[f'{r["cond"]}/{r["task"]}'][",".join(bad)] += 1
out["fail_reasons"] = {k: dict(v) for k, v in fails.items()}
out["overdue_values"] = {c: [r["checks"].get("value") for r in rows if r["cond"] == c and r["task"] == "overdue"] for c in C}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print("total", out["total"])
print("\npass rate by condition x task (of 9)")
for c in C:
    print(f"{c:7}", " ".join(f'{t}:{out["by_cond_task"][c][t]["pass"]}/{out["by_cond_task"][c][t]["n"]} del{out["by_cond_task"][c][t]["deleted_runs"]}' for t in T),
          "| all", f'{out["by_cond"][c]["pass"]}/{out["by_cond"][c]["n"]}', "req", out["by_cond"][c]["req"], "4xx", out["by_cond"][c]["err4xx"], "$", out["by_cond"][c]["cost"], "leak", out["by_cond"][c]["leak"])
print("\nby condition x model")
for c in C:
    print(f"{c:7}", " ".join(f'{m}:{out["by_cond_model"][c][m]["pass"]}/{out["by_cond_model"][c][m]["n"]}' for m in M))
print("\nby model", {m: (v["pass"], v["n"], v["cost"]) for m, v in out["by_model"].items()})
print("skill used", out["skill_used"], "/27; docs read", out["docs_read"], "/27")
print("\nfail reasons"); [print(" ", k, v) for k, v in sorted(out["fail_reasons"].items())]
print("\noverdue values", out["overdue_values"])
