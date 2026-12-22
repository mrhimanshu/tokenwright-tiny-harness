import sys

_OPS2 = ("**", "//")
_OPS1 = "+-*%()"


def _tokenize(expr: str):
    tokens = []
    i, n = 0, len(expr)
    while i < n:
        c = expr[i]
        if c == " ":
            i += 1
            continue
        if c.isdigit():
            j = i
            while j < n and expr[j].isdigit():
                j += 1
            lit = expr[i:j]
            if len(lit) > 1 and lit[0] == "0":
                raise SyntaxError("leading zeros in decimal integer literals are not permitted")
            tokens.append(("num", int(lit)))
            i = j
            continue
        two = expr[i:i + 2]
        if two in _OPS2:
            tokens.append(("op", two))
            i += 2
            continue
        if c in _OPS1:
            tokens.append(("op", c))
            i += 1
            continue
        raise SyntaxError(f"invalid character {c!r} at position {i}")
    tokens.append(("end", None))
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.pos = 0

    def peek(self):
        return self.toks[self.pos]

    def is_op(self, *ops):
        t = self.toks[self.pos]
        return t[0] == "op" and t[1] in ops

    def advance(self):
        t = self.toks[self.pos]
        self.pos += 1
        return t

    # expr: term (('+'|'-') term)*
    def parse_expr(self):
        val = self.parse_term()
        while self.is_op("+", "-"):
            op = self.advance()[1]
            rhs = self.parse_term()
            val = val + rhs if op == "+" else val - rhs
        return val

    # term: factor (('*'|'//'|'%') factor)*
    def parse_term(self):
        val = self.parse_factor()
        while self.is_op("*", "//", "%"):
            op = self.advance()[1]
            rhs = self.parse_factor()
            if op == "*":
                val = val * rhs
            elif op == "//":
                val = val // rhs
            else:
                val = val % rhs
        return val

    # factor: ('+'|'-') factor | power
    def parse_factor(self):
        neg = False
        while self.is_op("+", "-"):
            if self.advance()[1] == "-":
                neg = not neg
        val = self.parse_power()
        return -val if neg else val

    # power: atom ['**' factor]
    def parse_power(self):
        base = self.parse_atom()
        if self.is_op("**"):
            self.advance()
            exp = self.parse_factor()
            return base ** exp
        return base

    # atom: NUMBER | '(' expr ')'
    def parse_atom(self):
        t = self.advance()
        if t[0] == "num":
            return t[1]
        if t == ("op", "("):
            val = self.parse_expr()
            if not self.is_op(")"):
                raise SyntaxError("expected ')'")
            self.advance()
            return val
        raise SyntaxError(f"unexpected token {t[1]!r}")


def calc(expr: str) -> int:
    tokens = _tokenize(expr)
    old = sys.getrecursionlimit()
    needed = 4 * len(tokens) + 1000
    if needed > old:
        sys.setrecursionlimit(needed)
    try:
        p = _Parser(tokens)
        val = p.parse_expr()
        if p.peek()[0] != "end":
            raise SyntaxError(f"unexpected token {p.peek()[1]!r}")
        return val
    finally:
        if needed > old:
            sys.setrecursionlimit(old)
