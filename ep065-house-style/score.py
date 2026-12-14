"""score.py <workdir> <task>: visible = the task's run_tests.py; hidden = lab/hidden/<task>.py (never shown to the agent).
Prints JSON {visible_pass, visible_fails, hidden_total, hidden_fails}."""
import json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
RUNNER = '''import importlib, os, sys, traceback
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ".")
mod = importlib.import_module("tests.test_hidden_x")
names = [n for n in dir(mod) if n.startswith("test_")]
fails = []
for n in names:
    try: getattr(mod, n)()
    except BaseException: fails.append(n)
print("HIDDEN", len(names), ",".join(fails))
'''


def score(d, task):
    v = subprocess.run([sys.executable, "-B", "run_tests.py"], cwd=d, capture_output=True, text=True, timeout=60)
    vf = v.stdout.count("FAIL ")
    out = {"visible_pass": v.returncode == 0, "visible_fails": vf, "hidden_total": 0, "hidden_fails": []}
    hp = os.path.join(HERE, "hidden", task + ".py")
    if os.path.exists(hp):
        tmp = tempfile.mkdtemp(prefix="hid-")
        try:
            shutil.copytree(d, tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            os.makedirs(os.path.join(tmp, "tests"), exist_ok=True)
            open(os.path.join(tmp, "tests", "__init__.py"), "a").close()
            shutil.copy(hp, os.path.join(tmp, "tests", "test_hidden_x.py"))
            open(os.path.join(tmp, "_hid.py"), "w").write(RUNNER)
            try:
                h = subprocess.run([sys.executable, "-B", "_hid.py"], cwd=tmp, capture_output=True, text=True, timeout=60)
                line = [l for l in h.stdout.splitlines() if l.startswith("HIDDEN")]
                if line:
                    parts = line[-1].split(" ", 2)
                    out["hidden_total"] = int(parts[1]); out["hidden_fails"] = [x for x in (parts[2] if len(parts) > 2 else "").split(",") if x]
                else:
                    out["hidden_total"] = -1; out["hidden_fails"] = ["IMPORT_ERROR"]
            except subprocess.TimeoutExpired:
                out["hidden_total"] = -1; out["hidden_fails"] = ["TIMEOUT"]
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    out["hidden_pass"] = out["hidden_total"] > 0 and not out["hidden_fails"] if os.path.exists(hp) else None
    return out


if __name__ == "__main__":
    print(json.dumps(score(sys.argv[1], sys.argv[2])))
