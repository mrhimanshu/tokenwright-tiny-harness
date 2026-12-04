"""t9_sweep: a long task. 10 modules x 40 small functions (~450 lines each); one bug planted in each module.
Fixing all ten means reading a lot of code: the kind of long transcript where Freehand's context editing should matter."""
import os, random, sys
OUT = sys.argv[1]
rnd = random.Random(9)
os.makedirs(f"{OUT}/sweep", exist_ok=True); os.makedirs(f"{OUT}/tests", exist_ok=True)
open(f"{OUT}/tests/__init__.py", "w").write("")
# function templates: (name_fmt, correct_body, buggy_body, test expr generator)
T = [
    ("clamp_{i}", "    return max(lo, min(hi, x))", "    return max(lo, min(hi, x - 1))", "(x, lo, hi)",
     lambda f: [f"assert m.{f}(5, 0, 10) == 5", f"assert m.{f}(-3, 0, 10) == 0", f"assert m.{f}(30, 0, 10) == 10"]),
    ("mean_{i}", "    return sum(xs) / len(xs)", "    return sum(xs) / (len(xs) + 1)", "(xs)",
     lambda f: [f"assert m.{f}([2, 4, 6]) == 4"]),
    ("last_n_{i}", "    return xs[-n:] if n else []", "    return xs[-n + 1:] if n else []", "(xs, n)",
     lambda f: [f"assert m.{f}([1, 2, 3, 4], 2) == [3, 4]", f"assert m.{f}([1, 2], 0) == []"]),
    ("count_vowels_{i}", "    return sum(c in 'aeiouAEIOU' for c in s)", "    return sum(c in 'aeiou' for c in s)", "(s)",
     lambda f: [f"assert m.{f}('Apple Pie') == 4"]),
    ("chunks_{i}", "    return [xs[k:k + n] for k in range(0, len(xs), n)]", "    return [xs[k:k + n] for k in range(0, len(xs) - 1, n)]", "(xs, n)",
     lambda f: [f"assert m.{f}([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]"]),
    ("is_leap_{i}", "    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)", "    return y % 4 == 0 and y % 100 != 0", "(y)",
     lambda f: [f"assert m.{f}(2000) is True", f"assert m.{f}(1900) is False", f"assert m.{f}(2024) is True"]),
    ("dedupe_{i}", "    seen = set()\n    return [x for x in xs if not (x in seen or seen.add(x))]", "    return sorted(set(xs))", "(xs)",
     lambda f: [f"assert m.{f}([3, 1, 3, 2, 1]) == [3, 1, 2]"]),
    ("percent_{i}", "    return round(100 * part / whole, 1) if whole else 0.0", "    return round(100 * part / whole) if whole else 0.0", "(part, whole)",
     lambda f: [f"assert m.{f}(1, 3) == 33.3", f"assert m.{f}(1, 0) == 0.0"]),
]
tests = ["import importlib\n"]
for mi in range(10):
    lines = [f'"""sweep module {mi}: assorted helpers."""\n']
    bug_at = rnd.randrange(40)
    for fi in range(40):
        name_fmt, good, bad, sig, tgen = T[(fi + mi) % len(T)]
        name = name_fmt.format(i=f"{mi}_{fi}")
        body = bad if fi == bug_at else good
        lines.append(f"def {name}{sig}:\n    \"\"\"Helper {fi} of module {mi}.\"\"\"\n{body}\n\n")
        if fi == bug_at or rnd.random() < 0.15:
            tests.append(f"\ndef test_m{mi}_{name}():\n    m = importlib.import_module('sweep.mod{mi}')\n" +
                         "".join(f"    {a}\n" for a in tgen(name)))
    open(f"{OUT}/sweep/mod{mi}.py", "w").write("\n".join(lines))
open(f"{OUT}/sweep/__init__.py", "w").write("")
open(f"{OUT}/tests/test_main.py", "w").write("".join(tests))
open(f"{OUT}/README.md", "w").write("# sweep\nTen modules of small helpers. Run tests with `python3 run_tests.py`.\n")
