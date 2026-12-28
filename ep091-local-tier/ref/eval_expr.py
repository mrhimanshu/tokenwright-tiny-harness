import re, datetime, fnmatch, string, random
from fractions import Fraction
from collections import Counter, OrderedDict
def eval_expr(s):
    toks = re.findall(r"\d+|[-+*/()]", s); pos = [0]
    def peek(): return toks[pos[0]] if pos[0] < len(toks) else None
    def take(): pos[0] += 1; return toks[pos[0] - 1]
    def expr():
        v = term()
        while peek() in ("+", "-"):
            v = v + term() if take() == "+" else v - term()
        return v
    def term():
        v = unary()
        while peek() in ("*", "/"):
            if take() == "*": v = v * unary()
            else:
                d = unary()
                if d == 0: raise ZeroDivisionError
                v = v / d
        return v
    def unary():
        if peek() == "-": take(); return -unary()
        if peek() == "(":
            take(); v = expr(); take(); return v
        return Fraction(int(take()))
    return expr()

eval_expr = eval_expr
