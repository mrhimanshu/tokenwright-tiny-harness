"""score(task, stdout_text) -> dict; compares to ref/<task>.out"""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
REF = {t: open(os.path.join(HERE, "ref", t + ".out")).read() for t in ("fluid", "blur", "hash", "mandel", "mandel2", "dice")}
TOL = 1e-4

def score(task, out):
    ref = REF[task]
    if task == "fluid":
        rl = [l.split() for l in ref.strip().splitlines()]
        ol = [l.split() for l in out.strip().splitlines()]
        n = len(rl); bad = 0; mx = 0.0; parsed = 0
        for k in range(n):
            try:
                a = ol[k]; b = rl[k]
                e = max(abs(float(a[1]) - float(b[1])), abs(float(a[2]) - float(b[2])))
                if int(a[0]) != int(b[0]): raise ValueError
                parsed += 1
            except Exception:
                e = float("inf")
            mx = max(mx, e); bad += e > TOL
        return dict(units=n, wrong=bad, max_err=mx if mx != float("inf") else None, ok=(bad == 0 and len(ol) == n))
    rt = ref.split(); ot = out.split()
    n = len(rt); wrong = sum(1 for k in range(n) if k >= len(ot) or ot[k] != rt[k])
    if task in ("hash", "dice"):  # count numbers only (every 3rd token)
        n = n // 3; wrong = sum(1 for k in range(2, len(rt), 3) if k >= len(ot) or ot[k] != rt[k] or ot[k-2:k] != rt[k-2:k])
    return dict(units=n, wrong=wrong, max_err=None, ok=(wrong == 0 and len(ot) == len(rt)))

if __name__ == "__main__":
    import sys
    print(score(sys.argv[1], open(sys.argv[2]).read()))
