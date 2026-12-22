"""usage: python check.py <task> <candidate.py>  -> prints JSON
fixed   = the bug report's check passes
regress = differential fuzz cases where the candidate differs from the ORIGINAL module,
          counting only cases where the planted-bug module agrees with the original (so the bug itself is not counted)."""
import importlib.util, json, random, sys, os, signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasks import TASKS, original, buggy, _ap
import io, contextlib

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def cases(task, r):
    W = ["a", "to", "the", "word", "token", "edits", "rewrite", "x", "longerword", "Claude", "diff", "it's", "-", "q"]
    if task == "shlex":
        cs = "ab -_./@%+=:,'\"$\\ \t*?!#éZ9"
        for _ in range(400):
            s = "".join(r.choice(cs) for _ in range(r.randint(0, 12)))
            if "-" in s: continue                       # hyphens are the bug's own domain
            yield ("quote", s); yield ("split", s); yield ("splitnp", s); yield ("join", s.split())
    elif task == "textwrap":
        for _ in range(300):
            t = " ".join(r.choice(W) for _ in range(r.randint(0, 25)))
            w = r.randint(5, 30)
            yield ("wrap", t, w, None); yield ("fill", t, w); yield ("shorten", t, max(w, 12))
            yield ("indent", t.replace(" x ", "\n  x "), "> "); yield ("dedent", "    " + t.replace(" the ", "\n    the "))
            yield ("wrap", t, w, r.randint(1, 4))
    elif task == "heapq":
        for _ in range(300):
            d = [r.randint(-20, 20) for _ in range(r.randint(0, 15))]
            n = r.randint(0, 6)
            yield ("nsmallest", n, d); yield ("nlargest", n, d); yield ("nlargest_key", n, d); yield ("nsmallest_key", n, d)
            yield ("heapify", d); yield ("merge", sorted(d), sorted(d[::2])); yield ("pushpop", d)
    elif task == "fractions":
        for _ in range(300):
            a, b = r.randint(-50, 50), r.randint(1, 30); c, d = r.randint(-50, 50), r.randint(1, 30)
            yield ("arith", a, b, c, d); yield ("limit", a, b, r.randint(2, 40)); yield ("round", a, b, r.randint(0, 3))
            yield ("str", a, b); yield ("float", r.random() * 100 - 50); yield ("parse", f"{a}/{b}")
    elif task == "calendar":
        for _ in range(300):
            y = r.choice([r.randint(1, 3000), r.choice([2000, 1900, 2400, 1600])]); mth = r.randint(1, 12)
            if y % 400 == 0: continue                   # the bug's own domain (century leap years)
            yield ("isleap", y); yield ("monthrange", y, mth); yield ("weekday", y, mth, r.randint(1, 28))
            yield ("monthcal", y, mth); yield ("leapdays", y, y + r.randint(0, 50)); yield ("textmonth", y, mth)
    elif task == "statistics":
        for _ in range(300):
            d = [r.randint(-30, 30) for _ in range(r.randint(1, 12))]
            if len(d) % 2 == 0: d2 = d + [r.randint(0, 9)]   # median_low on even lengths is the bug's domain
            else: d2 = d
            yield ("median_low", d2); yield ("median", d); yield ("median_high", d); yield ("mean", d)
            yield ("mode", d); yield ("pstdev", d); yield ("variance", d) if len(d) > 1 else None
            yield ("quantiles", d) if len(d) > 1 else None; yield ("fmean", d)

def cases2(task, r):
    if task == "argparse":
        toks = ["-q", "--name", "bob", "-n", "3", "x", "y", "--tag", "a", "--mode", "fast", "slow", "--", "-k", "7", "--flag", "--nam"]
        for _ in range(500):
            yield ("parse", [r.choice(toks) for _ in range(r.randint(0, 7))])
        for _ in range(20): yield ("help", r.randint(40, 120))
    elif task == "_pydecimal":
        def d():
            return r.choice(["", "-"]) + str(r.randint(0, 10**r.randint(1, 12))) + r.choice(["", "." + str(r.randint(0, 999)), "E" + str(r.randint(-5, 5))])
        for _ in range(400):
            yield ("arith", d(), d()); yield ("quant", d()); yield ("misc", d())

def run(m, task, c):
    op, *a = c
    try:
        if task == "argparse":
            p = m.ArgumentParser(prog="t", exit_on_error=False)
            p.add_argument("-q", action="store_true"); p.add_argument("--name", "-n"); p.add_argument("--tag", action="append")
            p.add_argument("--mode", choices=["fast", "slow"]); p.add_argument("-k", type=int, default=0)
            p.add_argument("--flag", action="store_const", const=5); p.add_argument("rest", nargs="*")
            if op == "help":
                import os as _o; _o.environ["COLUMNS"] = str(a[0]); return p.format_help()
            with contextlib.redirect_stderr(io.StringIO()):
                try: return sorted(vars(p.parse_args(a[0])).items(), key=str)
                except SystemExit: return "EXIT"
        if task == "_pydecimal":
            D = m.Decimal
            if op == "arith":
                x, y = D(a[0]), D(a[1]); res = [x + y, x - y, x * y, x < y, x == y, x.compare_total(y), x.max(y), x.copy_sign(y)]
                if y: res += [x / y, x % y]
                return [str(v) for v in res]
            if op == "quant": x = D(a[0]); return [str(x.quantize(D("0.01"))), str(x.normalize()), str(round(x, 1)), str(x.to_integral_value())]
            if op == "misc": x = D(a[0]); return [str(abs(x)), str(-x), str(x.copy_negate()), str(x.sqrt()) if x >= 0 else "neg", x.adjusted(), float(x), str(x.ln()) if x > 0 else "-"]
        if task == "shlex":
            if op == "quote": return m.quote(a[0])
            if op == "split": return m.split(a[0])
            if op == "splitnp": return m.split(a[0], posix=False)
            if op == "join": return m.join(a[0])
        if task == "textwrap":
            if op == "wrap": return m.wrap(a[0], a[1]) if a[2] is None else m.wrap(a[0], a[1], max_lines=a[2])
            if op == "fill": return m.fill(a[0], a[1])
            if op == "shorten": return m.shorten(a[0], a[1])
            if op == "indent": return m.indent(a[0], a[1])
            if op == "dedent": return m.dedent(a[0])
        if task == "heapq":
            d = list(a[-1]) if op not in ("merge",) else None
            if op == "nsmallest": return m.nsmallest(a[0], a[1])
            if op == "nlargest": return m.nlargest(a[0], a[1])
            if op == "nlargest_key": return m.nlargest(a[0], a[1], key=lambda v: -abs(v))
            if op == "nsmallest_key": return m.nsmallest(a[0], a[1], key=abs) if a[0] != 1 else m.nsmallest(2, a[1], key=abs)
            if op == "heapify": m.heapify(d); return d
            if op == "merge": return list(m.merge(a[0], a[1]))
            if op == "pushpop":
                h, out = [], []
                for v in d: m.heappush(h, v)
                while h: out.append(m.heappop(h))
                return out
        if task == "fractions":
            F = m.Fraction
            if op == "arith":
                x, y = F(a[0], a[1]), F(a[2], a[3])
                res = [x + y, x - y, x * y, str(x), x < y, x == y, abs(x), -x, x ** 2]
                if y: res += [x / y, x // y, x % y]
                return [str(v) for v in res]
            if op == "limit": return str(F(a[0], a[1]).limit_denominator(a[2]))
            if op == "round": return str(round(F(a[0], a[1]), a[2])) + "|" + str(round(F(a[0], a[1])))
            if op == "str": return [str(F(a[0], a[1])), repr(F(a[0], a[1])), float(F(a[0], a[1]))]
            if op == "float": return str(F(a[0])) + "|" + str(F(a[0]).limit_denominator(1000))
            if op == "parse": return str(F(a[0]))
        if task == "calendar":
            if op == "isleap": return m.isleap(a[0])
            if op == "monthrange": return m.monthrange(a[0], a[1])
            if op == "weekday": return m.weekday(a[0], a[1], a[2])
            if op == "monthcal": return m.monthcalendar(a[0], a[1])
            if op == "leapdays": return m.leapdays(a[0], a[1])
            if op == "textmonth": return m.TextCalendar().formatmonth(a[0], a[1])
        if task == "statistics":
            return repr(getattr(m, op)(a[0]))
    except Exception as e:
        return "EXC:" + type(e).__name__
    return "UNKNOWN"

def main():
    task, path = sys.argv[1], sys.argv[2]
    signal.alarm(60)
    out = dict(loads=False, fixed=False, fuzz_n=0, regress=0, examples=[])
    tmpd = f"/tmp/ep080_ref_{os.getpid()}"; os.makedirs(tmpd, exist_ok=True)
    open(f"{tmpd}/o.py", "w").write(original(task)); open(f"{tmpd}/b.py", "w").write(buggy(task))
    o, b = load(f"{tmpd}/o.py", "ref_o_" + task), load(f"{tmpd}/b.py", "ref_b_" + task)
    try:
        c = load(path, "cand_" + task); out["loads"] = True
    except Exception as e:
        out["load_error"] = repr(e)[:300]; print(json.dumps(out)); return
    try: out["fixed"] = bool(eval(TASKS[task]["check"], {"m": c, "_ap": _ap}))
    except Exception as e: out["fix_error"] = repr(e)[:200]
    r = random.Random(80)
    gen = cases2(task, r) if task in ("argparse", "_pydecimal") else cases(task, r)
    for cs in gen:
        if cs is None: continue
        ro, rb = run(o, task, cs), run(b, task, cs)
        if ro != rb: continue
        out["fuzz_n"] += 1
        rc = run(c, task, cs)
        if rc != ro:
            out["regress"] += 1
            if len(out["examples"]) < 3: out["examples"].append([repr(cs)[:120], repr(ro)[:80], repr(rc)[:80]])
    print(json.dumps(out))

if __name__ == "__main__": main()
