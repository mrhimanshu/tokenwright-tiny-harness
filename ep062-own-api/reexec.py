"""Re-extract code from saved raw replies with the fixed extractor; re-run any script whose code changed.
Records without a raw reply that failed with syntax_error (old extractor) are moved to discarded_extractor.jsonl so run.py regenerates them."""
import json, os, re, subprocess, tempfile
import run
H = os.path.dirname(os.path.abspath(__file__))
recs = [json.loads(l) for l in open(os.path.join(H, "results.jsonl"))]
keep, disc, changed = [], [], 0
for r in recs:
    if "raw" not in r:
        if r["status"] == "syntax_error": disc.append(r); continue
        keep.append(r); continue
    new = run.extract(r["raw"])
    if new != r["code"]:
        changed += 1
        with tempfile.TemporaryDirectory() as d:
            f = os.path.join(d, "script.py"); open(f, "w").write(new)
            try:
                p = subprocess.run([run.PY, "-I", f], cwd=d, env=dict(os.environ, ANTHROPIC_API_KEY=run.KEY), capture_output=True, text=True, timeout=150)
                rc, out, err = p.returncode, p.stdout, p.stderr
            except subprocess.TimeoutExpired:
                rc, out, err = "timeout", "", ""
        old = r["status"]
        r.update(code=new, status=run.classify(rc, out, err), stdout=out[-1500:], stderr=err[-2500:],
                 traps=[k for k, rx in run.TRAPS.items() if re.search(rx, new)],
                 models_in_code=sorted(set(re.findall(r"claude-[a-z0-9\-\.]+", new))), reextracted=True)
        r["correct"] = r["status"] == "ran" and bool(run.TASKS[r["task"]]["check"](out))
        print("re-ran", r["writer"], r["arm"], r["task"], r["rep"], old, "->", r["status"], r["correct"])
    keep.append(r)
with open(os.path.join(H, "discarded_extractor.jsonl"), "a") as fh:
    for r in disc: fh.write(json.dumps(r) + "\n")
with open(os.path.join(H, "results.jsonl"), "w") as fh:
    for r in keep: fh.write(json.dumps(r) + "\n")
print("changed", changed, "discarded", len(disc), "kept", len(keep))
