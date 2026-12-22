"""usage: python check.py <task> <candidate.py>  -> JSON {passed, total, fails[:8], error}"""
import json, sys, os, signal, importlib.util, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from tasks import TASKS, cases
class TO(Exception): pass
def _alarm(*a): raise TO()
def main():
    task, path = sys.argv[1], sys.argv[2]; T = TASKS[task]
    cs = cases(task)
    res = dict(task=task, total=len(cs), passed=0, fails=[], error=None, timeouts=0)
    sys.setrecursionlimit(20000)
    try:
        spec = importlib.util.spec_from_file_location("cand", path); m = importlib.util.module_from_spec(spec)
        signal.signal(signal.SIGALRM, _alarm); signal.setitimer(signal.ITIMER_REAL, 10)
        spec.loader.exec_module(m); signal.setitimer(signal.ITIMER_REAL, 0)
        f = getattr(m, T["func"])
    except BaseException as e:
        res["error"] = "load: " + repr(e)[:300]; print(json.dumps(res)); return
    for args, exp in cs:
        signal.setitimer(signal.ITIMER_REAL, 1.0)
        try:
            got = ("ok", f(*args))
        except TO:
            got = ("timeout", None); res["timeouts"] += 1
        except RecursionError:
            got = ("raise", "RecursionError")
        except BaseException as e:
            got = ("raise", type(e).__name__)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        if exp[0] == "ok":
            ok = got[0] == "ok" and type(got[1]) is not bool and got[1] == exp[1] if task != "regex" else got == ("ok", exp[1])
            if task in ("regex", "fnm"): ok = got[0] == "ok" and bool(got[1]) == exp[1] and isinstance(got[1], bool)
            if task == "round": ok = got[0] == "ok" and isinstance(got[1], float) and repr(got[1]) == repr(exp[1])
            if task == "pint": ok = got[0] == "ok" and type(got[1]) is int and got[1] == exp[1]
            if task in ("fmt", "ffmt", "emph"): ok = got[0] == "ok" and type(got[1]) is str and got[1] == exp[1]
            if task == "dpkg" and got[0] == "ok": ok = got[1] in (-1, 0, 1) and got[1] == exp[1]
        else:
            ok = got[0] == "raise" and (got[1] == exp[1] or (exp[1] == "ValueError" and got[1] in ("ValueError",)))
        if ok: res["passed"] += 1
        elif len(res["fails"]) < 8: res["fails"].append(dict(args=repr(args)[:200], exp=repr(exp)[:120], got=repr(got)[:120]))
        if res["timeouts"] >= 25: res["error"] = "too many timeouts"; break
    print(json.dumps(res))
main()
