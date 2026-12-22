from functools import lru_cache


class _NFA:
    def __init__(self):
        self.eps = []
        self.trans = []

    def new(self):
        self.eps.append([])
        self.trans.append(None)
        return len(self.eps) - 1


class _Parser:
    def __init__(self, p):
        self.p = p
        self.i = 0

    def peek(self):
        return self.p[self.i] if self.i < len(self.p) else None

    def parse(self):
        node = self.alt()
        if self.i != len(self.p):
            raise ValueError("unbalanced parenthesis")
        return node

    def alt(self):
        branches = [self.concat()]
        while self.peek() == '|':
            self.i += 1
            branches.append(self.concat())
        if len(branches) == 1:
            return branches[0]
        return ('alt', branches)

    def concat(self):
        items = []
        while True:
            c = self.peek()
            if c is None or c == '|' or c == ')':
                break
            items.append(self.quantified())
        return ('cat', items)

    def quantified(self):
        node = self.atom()
        while self.peek() in ('*', '+', '?'):
            q = self.p[self.i]
            self.i += 1
            node = ({'*': 'star', '+': 'plus', '?': 'opt'}[q], node)
        return node

    def atom(self):
        c = self.peek()
        if c == '(':
            self.i += 1
            node = self.alt()
            if self.peek() != ')':
                raise ValueError("missing )")
            self.i += 1
            return node
        if c in ('*', '+', '?'):
            raise ValueError("nothing to repeat")
        if c == '[':
            return self.char_class()
        if c == '.':
            self.i += 1
            return ('pred', lambda ch: ch != '\n')
        if c == '\\':
            self.i += 1
            if self.i >= len(self.p):
                raise ValueError("trailing backslash")
            lit = self.p[self.i]
            self.i += 1
            return ('pred', lambda ch, lit=lit: ch == lit)
        self.i += 1
        return ('pred', lambda ch, lit=c: ch == lit)

    def class_char(self):
        if self.i >= len(self.p):
            raise ValueError("unterminated class")
        c = self.p[self.i]
        self.i += 1
        if c == '\\':
            if self.i >= len(self.p):
                raise ValueError("unterminated class")
            c = self.p[self.i]
            self.i += 1
        return c

    def char_class(self):
        self.i += 1  # [
        neg = False
        if self.peek() == '^':
            neg = True
            self.i += 1
        singles = set()
        ranges = []
        first = True
        while True:
            c = self.peek()
            if c is None:
                raise ValueError("unterminated class")
            if c == ']' and not first:
                self.i += 1
                break
            first = False
            lo = self.class_char()
            if (self.peek() == '-' and self.i + 1 < len(self.p)
                    and self.p[self.i + 1] != ']'):
                self.i += 1
                hi = self.class_char()
                ranges.append((lo, hi))
            else:
                singles.add(lo)

        def pred(ch):
            r = ch in singles
            if not r:
                for a, b in ranges:
                    if a <= ch <= b:
                        r = True
                        break
            return r != neg
        return ('pred', pred)


def _build(nfa, node):
    kind = node[0]
    if kind == 'pred':
        s = nfa.new()
        e = nfa.new()
        nfa.trans[s] = (node[1], e)
        return s, e
    if kind == 'cat':
        items = node[1]
        if not items:
            s = nfa.new()
            return s, s
        s, e = _build(nfa, items[0])
        for it in items[1:]:
            s2, e2 = _build(nfa, it)
            nfa.eps[e].append(s2)
            e = e2
        return s, e
    if kind == 'alt':
        s = nfa.new()
        e = nfa.new()
        for b in node[1]:
            bs, be = _build(nfa, b)
            nfa.eps[s].append(bs)
            nfa.eps[be].append(e)
        return s, e
    inner_s, inner_e = _build(nfa, node[1])
    if kind == 'star':
        s = nfa.new()
        e = nfa.new()
        nfa.eps[s] += [inner_s, e]
        nfa.eps[inner_e] += [inner_s, e]
        return s, e
    if kind == 'plus':
        e = nfa.new()
        nfa.eps[inner_e] += [inner_s, e]
        return inner_s, e
    if kind == 'opt':
        s = nfa.new()
        e = nfa.new()
        nfa.eps[s] += [inner_s, e]
        nfa.eps[inner_e].append(e)
        return s, e
    raise ValueError("bad node")


@lru_cache(maxsize=512)
def _compile(pattern):
    ast = _Parser(pattern).parse()
    nfa = _NFA()
    s, e = _build(nfa, ast)
    return nfa.eps, nfa.trans, s, e


def _closure(eps, states):
    seen = set(states)
    stack = list(states)
    while stack:
        x = stack.pop()
        for y in eps[x]:
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return seen


def fullmatch(pattern: str, s: str) -> bool:
    eps, trans, start, end = _compile(pattern)
    cur = _closure(eps, [start])
    for ch in s:
        nxt = []
        for st in cur:
            t = trans[st]
            if t is not None and t[0](ch):
                nxt.append(t[1])
        if not nxt:
            return False
        cur = _closure(eps, nxt)
    return end in cur
