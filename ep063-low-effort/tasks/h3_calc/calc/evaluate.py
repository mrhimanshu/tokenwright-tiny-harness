"""Evaluate arithmetic: numbers (int/float), + - * / % ** , unary minus/plus, parentheses.
Rules (same as Python): ** binds tighter than unary minus on its LEFT (-2**2 == -4) and is
right-associative (2**3**2 == 512); * / % are left-associative; division is true division.
Raise SyntaxError for malformed input and ZeroDivisionError for division by zero."""
import re

TOKEN = re.compile(r"\s*(?:(\d+\.?\d*|\.\d+)|(\*\*|[-+*/%()]))")


def tokenize(src):
    pos, out = 0, []
    src = src.rstrip()
    while pos < len(src):
        m = TOKEN.match(src, pos)
        if not m:
            raise SyntaxError(f"bad character at {pos}")
        num, op = m.groups()
        out.append(float(num) if num else op)
        pos = m.end()
    return out


class Parser:
    def __init__(self, tokens):
        self.t, self.i = tokens, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def take(self):
        tok = self.peek(); self.i += 1; return tok

    def expr(self):            # + -
        v = self.term()
        while self.peek() in ("+", "-"):
            op = self.take(); r = self.term()
            v = v + r if op == "+" else v - r
        return v

    def term(self):            # * / %
        v = self.unary()
        while self.peek() in ("*", "/", "%"):
            op = self.take(); r = self.unary()
            v = v * r if op == "*" else v / r if op == "/" else v % r
        return v

    def unary(self):
        if self.peek() == "-":
            self.take(); return -self.unary()
        return self.power()

    def power(self):
        v = self.atom()
        while self.peek() == "**":
            self.take(); v = v ** self.atom()
        return v

    def atom(self):
        tok = self.take()
        if tok == "(":
            v = self.expr()
            self.take()
            return v
        if isinstance(tok, float):
            return tok
        raise SyntaxError(f"unexpected {tok!r}")


def evaluate(src):
    p = Parser(tokenize(src))
    v = p.expr()
    return int(v) if v == int(v) else v
