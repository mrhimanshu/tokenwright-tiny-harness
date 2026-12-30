"""Re-run the FINAL checker on every saved app (r0 base checks, r1 base, r2 base+A, r3 base+A+B), then summarise -> summary.json.
Also compares with what the first checker version said at run time (results.jsonl / changes.jsonl) = robot false alarms."""
import json, os, subprocess, collections, sys
H = os.path.dirname(os.path.abspath(__file__))
R = {json.loads(l)["tag"]: json.loads(l) for l in open(os.path.join(H, "results.jsonl"))}
CH = {json.loads(l)["tag"]: json.loads(l) for l in open(os.path.join(H, "changes.jsonl"))}
EXTRA = {"r0": "", "r1": "", "r2": "A", "r3": "AB"}
final = {}
if "--nocheck" not in sys.argv:
    for tag, r in sorted(R.items()):
        for rnd in ["r0", "r1", "r2", "r3"]:
            d = os.path.join(H, "runs", tag, rnd)
            if os.path.exists(os.path.join(d, "app.html")):
                subprocess.run(["node", "check.mjs", r["app"], d, EXTRA[rnd]], cwd=H, capture_output=True, timeout=600)
for tag, r in R.items():
    for rnd in ["r0", "r1", "r2", "r3"]:
        f = os.path.join(H, "runs", tag, rnd, "checks.json")
        if os.path.exists(f) and os.path.exists(os.path.join(H, "runs", tag, rnd, "app.html")):
            final[(tag, rnd)] = {c["id"]: c for c in json.load(open(f))["checks"]}
AID = dict(tip="quick_tip", list="clear_done", stopwatch="lap_split", convert="metres", water="goal", split="remove", timer="break")
MODELS = ["h55", "s56", "o56"]; NAMES = {"h55": "claude-haiku-5-5", "s56": "claude-sonnet-5-6", "o56": "claude-opus-5-6"}
out = {"models": {}, "fails": [], "false_alarms": [], "fix_round": [], "changes": []}
for m in MODELS:
    tags = [t for t in R if t.startswith(m + "_")]
    r0 = [final[(t, "r0")] for t in tags]
    happy = [c["ok"] for x in r0 for c in x.values() if c["kind"] == "happy"]
    edge = [c["ok"] for x in r0 for c in x.values() if c["kind"] == "edge"]
    allpass = sum(all(c["ok"] for c in x.values()) for x in r0)
    chA = [final[(t, "r2")][AID[R[t]["app"]]]["ok"] for t in tags if (t, "r2") in final]
    chB = [final[(t, "r3")]["dark"]["ok"] for t in tags if (t, "r3") in final]
    broke = []
    for t in tags:
        if (t, "r3") not in final: continue
        start = "r1" if (t, "r1") in final else "r0"
        before = {k for k, c in final[(t, start)].items() if c["ok"]}
        for rnd in ["r2", "r3"]:
            for k in before:
                if k in final[(t, rnd)] and not final[(t, rnd)][k]["ok"]: broke.append((t, rnd, k))
    cost0 = sum(R[t]["r0"]["cost"] for t in tags); costc = sum(CH[t]["cost"] for t in tags if t in CH)
    out["models"][NAMES[m]] = dict(builds=len(tags), first_try_all_pass=allpass, happy=[sum(happy), len(happy)], edge=[sum(edge), len(edge)],
        changeA=[sum(chA), len(chA)], changeB_dark=[sum(chB), len(chB)], regressions=broke,
        cost_per_build=round(cost0 / len(tags), 4), cost_build_total=round(cost0, 3), cost_changes_total=round(costc, 3),
        median_lines_r0=sorted(R[t]["r0"]["lines"] for t in tags)[len(tags) // 2], median_api_s_r0=sorted(R[t]["r0"]["api_s"] for t in tags)[len(tags) // 2],
        median_out_tokens_r0=sorted(R[t]["r0"]["usage"]["out"] for t in tags)[len(tags) // 2])
for (tag, rnd), cs in sorted(final.items()):
    for k, c in cs.items():
        if not c["ok"]: out["fails"].append(dict(tag=tag, round=rnd, check=k, saw=c["saw"], want=c["want"]))
for tag, r in R.items():  # robot false alarms: flagged at run time, pass with the final checker
    for k in r["r0"]["failed"]:
        if final[(tag, "r0")].get(k, {}).get("ok"): out["false_alarms"].append(dict(tag=tag, round="r0", check=k))
    if "r1" in r:
        out["fix_round"].append(dict(tag=tag, target=r["r1"]["target"], r0_final_fail=[k for k, c in final[(tag, "r0")].items() if not c["ok"]],
                                     r1_final_fail=[k for k, c in final.get((tag, "r1"), {}).items() if not c["ok"]], bug=r["r1"]["bug"]))
for tag, c in CH.items():
    for rnd in ["r2", "r3"]:
        for k in c[rnd]["failed"]:
            if final.get((tag, rnd), {}).get(k, {}).get("ok"): out["false_alarms"].append(dict(tag=tag, round=rnd, check=k))
out["total_cost"] = round(sum(r["cost"] for r in R.values()) + sum(c["cost"] for c in CH.values()), 3)
out["n_checks_run"] = sum(len(cs) for cs in final.values())
json.dump(out, open(os.path.join(H, "summary.json"), "w"), indent=1)
for k, v in out["models"].items(): print(k, {x: y for x, y in v.items() if x != "regressions"}, "regressions:", v["regressions"])
print("FAILS (final checker):"); [print(" ", f) for f in out["fails"]]
print("ROBOT FALSE ALARMS:"); [print(" ", f) for f in out["false_alarms"]]
print("FIX ROUND:"); [print(" ", f) for f in out["fix_round"]]
print("total cost", out["total_cost"], "checks run", out["n_checks_run"])
