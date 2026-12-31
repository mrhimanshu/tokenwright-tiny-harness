import json, subprocess, sys, tempfile, os
keep = []
for i, l in enumerate(open("tasks_raw.jsonl")):
    o = json.loads(l); res = {}
    for k in ("good", "bad"):
        fails = 0
        for t in o["tests"]:
            src = o[k] + "\n\n" + t + "\n"
            p = subprocess.run([sys.executable, "-I", "-c", src], capture_output=True, timeout=10)
            fails += p.returncode != 0
        res[k] = fails
    ok = res["good"] == 0 and res["bad"] > 0
    print(i, o["name"], res, "KEEP" if ok else "drop")
    if ok: o["id"] = f"t{len(keep):02d}"; o["bad_fails"] = res["bad"]; keep.append(o)
json.dump(keep, open("tasks.json", "w"), indent=1); print(len(keep), "kept")
