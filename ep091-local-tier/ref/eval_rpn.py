import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q

def eval_rpn(tokens):
    st = []
    for t in tokens:
        if t in "+-*/" and len(t) == 1:
            b, a = st.pop(), st.pop()
            st.append(a + b if t == "+" else a - b if t == "-" else a * b if t == "*" else int(a / b) if abs(a) < 2**52 else _tdiv(a, b))
        else: st.append(int(t))
    return st[0]

eval_rpn = eval_rpn
