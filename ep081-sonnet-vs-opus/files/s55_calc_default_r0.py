import sys


def _tokenize(s):
    toks = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
        elif c in "0123456789":
            j = i
            while j < n and s[j] in "0123456789":
                j += 1
            toks.append(int(s[i:j]))
            i = j
        elif c == '*':
            if i + 1 < n and s[i + 1] == '*':
                toks.append('**')
                i += 2
            else:
                toks.append('*')
                i += 1
        elif c == '/':
            if i + 1 < n and s[i + 1] == '/':
                toks.append('//')
                i += 2
            else:
                raise ValueError("true division not supported")
        elif c in "+-%()":
            toks.append(c)
            i += 1
        else:
            raise ValueError("bad character %r" % c)
    return toks


class _Parser:
    def __init__(self, toks):
        self.toks = toks
        self.pos = 0

    def peek(self):
        if self.pos < len(self.toks):
            return self.toks[self.pos]
        return None

    def next(self):
        t = self.peek()
        self.pos += 1
        return t

    def expr(self):
        v = self.term()
        while True:
            t = self.peek()
            if t == '+':
                self.pos += 1
                v = v + self.term()
            elif t == '-':
                self.pos += 1
                v = v - self.term()
            else:
                return v

    def term(self):
        v = self.factor()
        while True:
            t = self.peek()
            if t == '*':
                self.pos += 1
                v = v * self.factor()
            elif t == '//':
                self.pos += 1
                r = self.factor()
                v = v // r
            elif t == '%':
                self.pos += 1
                r = self.factor()
                v = v % r
            else:
                return v

    def factor(self):
        neg = False
        while True:
            t = self.peek()
            if t == '-':
                neg = not neg
                self.pos += 1
            elif t == '+':
                self.pos += 1
            else:
                break
        v = self.power()
        return -v if neg else v

    def power(self):
        base = self.atom()
        if self.peek() == '**':
            self.pos += 1
            e = self.factor()
            return base ** e
        return base

    def atom(self):
        t = self.next()
        if isinstance(t, int):
            return t
        if t == '(':
            v = self.expr()
            if self.next() != ')':
                raise ValueError("expected )")
            return v
        raise ValueError("unexpected token %r" % (t,))


def calc(expr: str) -> int:
    toks = _tokenize(expr)
    old = sys.getrecursionlimit()
    if old < 20000:
        sys.setrecursionlimit(20000)
    try:
        p = _Parser(toks)
        v = p.expr()
        if p.pos != len(toks):
            raise ValueError("trailing tokens")
        return v
    finally:
        sys.setrecursionlimit(old)
