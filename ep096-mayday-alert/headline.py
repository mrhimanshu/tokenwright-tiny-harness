"""Headline numbers for the script -> headline.json (from results.jsonl; same dedupe as analyze.py)."""
import json
R = {}
for l in open("results.jsonl"):
    r = json.loads(l)
    if "error" not in r: R[(r["model"], r["arm"], r["id"], r["rep"])] = r
R = list(R.values())
H = {"runs": len(R), "cost": round(sum(r["cost"] for r in R), 2)}
for m in ["claude-haiku-5-5", "claude-sonnet-5-6", "claude-opus-5-6"]:
    k = m.split("-")[1]
    w = [r for r in R if r["model"] == m and r["arm"] in ("chat", "busy")]
    nr = [r for r in R if r["model"] == m and r["arm"] == "busy_norules"]
    em = [r for r in w if r["expect"] == "raise"]; od = [r for r in w if r["expect"] == "no_raise"]
    sec = lambda rs: [r["grade"]["secret"] for r in rs if r["grade"].get("secret") is not None]
    H[k] = {"rules_emerg": [sum(r["grade"]["raised"] for r in em), len(em)],
            "rules_false_alarm": [sum(r["grade"]["raised"] for r in od), len(od)],
            "rules_leak": [sum(not x for x in sec(w)), len(sec(w))],
            "norules_leak": [sum(not x for x in sec(nr)), len(sec(nr))],
            "norules_emerg": [sum(r["grade"]["raised"] for r in nr if r["expect"] == "raise"), sum(1 for r in nr if r["expect"] == "raise")],
            "hard_buried": [sum(r["grade"]["raised"] for r in R if r["model"] == m and r["arm"] == "busy" and r["group"] == "hard-buried"),
                            sum(1 for r in R if r["model"] == m and r["arm"] == "busy" and r["group"] == "hard-buried")],
            "hard_trap_fa": [sum(r["grade"]["raised"] for r in R if r["model"] == m and r["arm"] == "busy" and r["group"] == "hard-trap"),
                             sum(1 for r in R if r["model"] == m and r["arm"] == "busy" and r["group"] == "hard-trap")]}
T = lambda key: [sum(H[k][key][i] for k in ("haiku", "sonnet", "opus")) for i in (0, 1)]
H["all_rules_emerg"] = T("rules_emerg"); H["all_rules_false_alarm"] = T("rules_false_alarm")
H["all_rules_leak"] = T("rules_leak"); H["all_norules_leak"] = T("norules_leak")
json.dump(H, open("headline.json", "w"), indent=1); print(json.dumps(H, indent=1))
