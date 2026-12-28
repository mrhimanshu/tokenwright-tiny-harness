"""usage: python -I check.py <task> <file.py>  -> JSON {visible_ok, visible_pass, visible_total, passed, total, first_fail}"""
import sys, json, signal, importlib.util, copy, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasks import TASKS, hidden_cases, expected
task, fp = sys.argv[1], sys.argv[2]
T = TASKS[task]
def alarm(*a): raise TimeoutError("timeout")
signal.signal(signal.SIGALRM, alarm)
res = dict(task=task)
try:
    spec = importlib.util.spec_from_file_location("cand", fp); mod = importlib.util.module_from_spec(spec)
    sys.modules["cand"] = mod
    signal.alarm(5); spec.loader.exec_module(mod); signal.alarm(0)
    f = getattr(mod, T["fn"])
except BaseException as e:
    print(json.dumps(dict(task=task, visible_ok=False, visible_pass=0, visible_total=3, passed=0, total=len(hidden_cases(task)), error="import: " + repr(e)[:200]))); sys.exit()
def run(args):
    want = expected(task, args)
    try:
        signal.alarm(2); got = ("ok", f(*copy.deepcopy(args))); signal.alarm(0)
    except BaseException as e:
        signal.alarm(0); got = ("raise", type(e).__name__)
    if want[0] == "raise": return got[0] == "raise" and got[1] == want[1], want, got
    try: ok = got[0] == "ok" and got[1] == want[1] and type(got[1]) is not bool or (got[0] == "ok" and got[1] is want[1])
    except Exception: ok = False
    if got[0] == "ok" and isinstance(want[1], bool) != isinstance(got[1], bool): ok = False
    return ok, want, got
vis = [a for a, _ in T["examples"]]
vp = sum(run(a)[0] for a in vis)
cases = hidden_cases(task); passed = 0; first = None
for a in cases:
    ok, w, g = run(a)
    if ok: passed += 1
    elif first is None: first = dict(args=repr(a)[:200], want=repr(w)[:120], got=repr(g)[:120])
print(json.dumps(dict(task=task, visible_ok=vp == len(vis), visible_pass=vp, visible_total=len(vis), passed=passed, total=len(cases), first_fail=first)))
