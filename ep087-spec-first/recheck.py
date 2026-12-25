"""Re-run check.py on every saved module (after the sys.modules loader fix) and rewrite results.jsonl scores; keeps results_orig.jsonl."""
import json, subprocess, sys, os, shutil
H = os.path.dirname(os.path.abspath(__file__))
for name, d in (("results.jsonl", "files"), ("results_vague.jsonl", "files_vague")):
    p = os.path.join(H, name)
    if not os.path.exists(p): continue
    if not os.path.exists(p.replace(".jsonl", "_orig.jsonl")): shutil.copy(p, p.replace(".jsonl", "_orig.jsonl"))
    out = []
    for l in open(p):
        r = json.loads(l); fp = os.path.join(H, d, r["tag"] + ".py")
        if open(fp).read().strip():
            c = json.loads(subprocess.run([sys.executable, "-I", os.path.join(H, "check.py"), r["task"], fp], capture_output=True, text=True, cwd="/tmp").stdout)
            if c["passed"] != r["passed"]: print("changed", r["tag"], r["passed"], "->", c["passed"])
            r.update(passed=c["passed"], fails=c["fails"], solved=c["passed"] == r["total"]); r.pop("error", None)
            if c.get("error"): r["error"] = c["error"]
        out.append(r)
    open(p, "w").write("".join(json.dumps(r) + "\n" for r in out))
