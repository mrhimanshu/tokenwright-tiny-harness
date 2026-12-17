"""Run a model's code against a task's hidden tests in a subprocess (timeout 10 s).
strict  = the function must exist under the exact name from the typed spec.
lenient = if that name is missing, use the closest top-level function name (difflib), so we can separate
          'built the wrong thing' from 'built the right thing under another name'."""
import json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from tasks import TASKS
T = {t["id"]: t for t in TASKS}

RUNNER = r'''
import json, sys, difflib, types
src = open(sys.argv[1]).read(); fn = sys.argv[2]; tests = json.load(open(sys.argv[3]))
g = {"__name__": "candidate"}
try:
    exec(compile(src, "candidate.py", "exec"), g)
except BaseException as e:
    print(json.dumps({"load_error": repr(e)[:200]})); sys.exit()
funcs = [k for k, v in g.items() if isinstance(v, types.FunctionType) and not k.startswith("_")]
name = fn if fn in g and callable(g[fn]) else None
alt = None
if not name:
    m = difflib.get_close_matches(fn, funcs, n=1, cutoff=0.0)
    alt = m[0] if m else None
f = g.get(name or alt)
res = []
for args, exp in tests:
    try:
        out = f(*args)
        if isinstance(exp, str) and exp.startswith("RAISES:"):
            res.append(False)
        else:
            if isinstance(out, tuple): out = list(out)
            res.append(out == exp)
    except Exception as e:
        res.append(isinstance(exp, str) and exp == "RAISES:" + type(e).__name__ or
                   (isinstance(exp, str) and exp.startswith("RAISES:ValueError") and isinstance(e, ValueError)))
print(json.dumps({"name_ok": bool(name), "alt": alt, "funcs": funcs, "res": res}))
'''


def extract(text):
    m = re.search(r"```(?:python|py)?[ \t]*\n(.*?)^```[ \t]*$", text, re.S | re.M)
    return m.group(1) if m else text


def grade(task_id, code):
    t = T[task_id]
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "c.py"), "w").write(code)
        open(os.path.join(d, "r.py"), "w").write(RUNNER)
        json.dump(t["tests"], open(os.path.join(d, "t.json"), "w"))
        try:
            p = subprocess.run([sys.executable, "-I", os.path.join(d, "r.py"), os.path.join(d, "c.py"), t["fn"], os.path.join(d, "t.json")],
                               capture_output=True, text=True, timeout=10, cwd=d)
            out = json.loads(p.stdout.strip().splitlines()[-1])
        except Exception as e:
            out = {"load_error": "runner: " + repr(e)[:150]}
    n = len(t["tests"])
    if "load_error" in out:
        return dict(n=n, passed=0, strict=False, lenient=False, name_ok=False, alt=None, err=out["load_error"])
    passed = sum(out["res"])
    full = passed == n
    return dict(n=n, passed=passed, strict=full and out["name_ok"], lenient=full, name_ok=out["name_ok"], alt=out["alt"],
                funcs=out["funcs"], res=out["res"])


if __name__ == "__main__":
    for t in TASKS:
        r = grade(t["id"], t["ref"])
        print(t["id"], r["passed"], "/", r["n"], r["strict"])
