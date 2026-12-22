"""A small regular-expression engine supporting fullmatch semantics.

Implementation: parse the pattern into an AST, compile it to a Thompson NFA,
and simulate the NFA over the input with state sets. This runs in
O(len(pattern) * len(s)) time, so nested quantifiers cannot cause
exponential backtracking.
"""

# NFA state kinds
_PRED = 0   # consumes one character satisfying a predicate
_SPLIT = 1  # epsilon transition to out1 and out2
_MATCH = 2  # accepting state


class _Parser:
    def __init__(self, pattern):
        self.p = pattern
        self.i = 0

    def peek(self):
        return self.p[self.i] if self.i < len(self.p) else None

    def parse(self):
        node = self.parse_alt()
        if self.i != len(self.p):
            # Only possible with an unmatched ')'
            raise ValueError("unbalanced parenthesis in pattern")
        return node

    def parse_alt(self):
        branches = [self.parse_concat()]
        while self.peek() == '|':
            self.i += 1
            branches.append(self.parse_concat())
        if len(branches) == 1:
            return branches[0]
        return ('alt', branches)

    def parse_concat(self):
        items = []
        while True:
            c = self.peek()
            if c is None or c == '|' or c == ')':
                break
            atom = self.parse_atom()
            while self.peek() in ('*', '+', '?'):
                q = self.peek()
                self.i += 1
                if q == '*':
                    atom = ('star', atom)
                elif q == '+':
                    atom = ('plus', atom)
                else:
                    atom = ('opt', atom)
            items.append(atom)
        if not items:
            return ('empty',)
        if len(items) == 1:
            return items[0]
        return ('cat', items)

    def parse_escaped_char(self):
        # Assumes the backslash has already been consumed.
        if self.i >= len(self.p):
            raise ValueError("trailing backslash in pattern")
        c = self.p[self.i]
        self.i += 1
        return c

    def parse_atom(self):
        c = self.p[self.i]
        self.i += 1
        if c == '(':
            node = self.parse_alt()
            if self.peek() != ')':
                raise ValueError("missing ')' in pattern")
            self.i += 1
            return node
        if c == '.':
            return ('pred', lambda ch: ch != '\n')
        if c == '[':
            return ('pred', self.parse_class())
        if c == '\\':
            lit = self.parse_escaped_char()
            return ('pred', lambda ch, lit=lit: ch == lit)
        if c in ('*', '+', '?'):
            raise ValueError("quantifier without preceding atom")
        return ('pred', lambda ch, lit=c: ch == lit)

    def parse_class(self):
        # Assumes '[' has been consumed.
        negate = False
        if self.peek() == '^':
            negate = True
            self.i += 1
        singles = set()
        ranges = []
        first = True
        while True:
            if self.i >= len(self.p):
                raise ValueError("unterminated character class")
            c = self.p[self.i]
            if c == ']' and not first:
                self.i += 1
                break
            first = False
            # Read one class element (possibly escaped)
            if c == '\\':
                self.i += 1
                lo = self.parse_escaped_char()
            else:
                lo = c
                self.i += 1
            # Check for range "lo-hi"
            if (self.i + 1 < len(self.p) and self.p[self.i] == '-'
                    and self.p[self.i + 1] != ']'):
                self.i += 1  # skip '-'
                h = self.p[self.i]
                if h == '\\':
                    self.i += 1
                    hi = self.parse_escaped_char()
                else:
                    hi = h
                    self.i += 1
                if ord(lo) > ord(hi):
                    raise ValueError("bad character range")
                ranges.append((ord(lo), ord(hi)))
            else:
                singles.add(lo)

        def pred(ch, singles=frozenset(singles), ranges=tuple(ranges),
                 negate=negate):
            hit = ch in singles
            if not hit:
                o = ord(ch)
                for lo, hi in ranges:
                    if lo <= o <= hi:
                        hit = True
                        break
            return hit != negate

        return pred


class _NFABuilder:
    def __init__(self):
        self.kind = []
        self.pred = []
        self.out1 = []
        self.out2 = []
        # State 0 is the single accepting state.
        self.match = self._new(_MATCH, None, None, None)

    def _new(self, kind, pred, o1, o2):
        self.kind.append(kind)
        self.pred.append(pred)
        self.out1.append(o1)
        self.out2.append(o2)
        return len(self.kind) - 1

    def build(self, node, nxt):
        """Return the start state of an NFA fragment for `node` that
        continues into state `nxt`."""
        tag = node[0]
        if tag == 'empty':
            return nxt
        if tag == 'pred':
            return self._new(_PRED, node[1], nxt, None)
        if tag == 'cat':
            for child in reversed(node[1]):
                nxt = self.build(child, nxt)
            return nxt
        if tag == 'alt':
            starts = [self.build(c, nxt) for c in node[1]]
            s = starts[-1]
            for st in reversed(starts[:-1]):
                s = self._new(_SPLIT, None, st, s)
            return s
        if tag == 'opt':
            body = self.build(node[1], nxt)
            return self._new(_SPLIT, None, body, nxt)
        if tag == 'star':
            sp = self._new(_SPLIT, None, None, nxt)
            body = self.build(node[1], sp)
            self.out1[sp] = body
            return sp
        if tag == 'plus':
            sp = self._new(_SPLIT, None, None, nxt)
            body = self.build(node[1], sp)
            self.out1[sp] = body
            return body
        raise ValueError("unknown node")


def _closure(states, kind, out1, out2):
    seen = set(states)
    stack = list(states)
    while stack:
        s = stack.pop()
        if kind[s] == _SPLIT:
            for t in (out1[s], out2[s]):
                if t is not None and t not in seen:
                    seen.add(t)
                    stack.append(t)
    return seen


def fullmatch(pattern: str, s: str) -> bool:
    ast = _Parser(pattern).parse()
    nfa = _NFABuilder()
    start = nfa.build(ast, nfa.match)
    kind, pred, out1, out2 = nfa.kind, nfa.pred, nfa.out1, nfa.out2

    cur = _closure([start], kind, out1, out2)
    for ch in s:
        moved = [out1[st] for st in cur
                 if kind[st] == _PRED and pred[st](ch)]
        if not moved:
            return False
        cur = _closure(moved, kind, out1, out2)
    return any(kind[st] == _MATCH for st in cur)
