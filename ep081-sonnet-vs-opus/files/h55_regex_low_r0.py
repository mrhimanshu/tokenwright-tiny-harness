"""
A small regular-expression engine supporting fullmatch semantics.

Supported syntax: literals, '.', character classes ([abc], [a-z], [^...]),
postfix '*', '+', '?', grouping '( )', alternation '|', and '\\' escapes.

The pattern is parsed into an AST, compiled to a Thompson-style NFA, and
simulated over the input by tracking sets of active states. This runs in
time proportional to len(pattern) * len(s), so nested quantifiers such as
(a*)*b cannot cause exponential backtracking.

As in Python's re (without DOTALL), '.' does not match '\\n'.
"""


def _parse(pattern):
    p = pattern
    n = len(p)
    pos = 0

    def peek():
        return p[pos] if pos < n else None

    def parse_alt():
        nonlocal pos
        branches = [parse_concat()]
        while peek() == '|':
            pos += 1
            branches.append(parse_concat())
        return branches[0] if len(branches) == 1 else ('alt', branches)

    def parse_concat():
        items = []
        while pos < n and p[pos] not in '|)':
            items.append(parse_repeat())
        return ('cat', items)

    def parse_repeat():
        nonlocal pos
        node = parse_atom()
        while pos < n and p[pos] in '*+?':
            op = p[pos]
            pos += 1
            node = ({'*': 'star', '+': 'plus', '?': 'opt'}[op], node)
        return node

    def char_pred(c):
        return ('pred', lambda x, c=c: x == c)

    def parse_atom():
        nonlocal pos
        c = p[pos]
        if c == '(':
            pos += 1
            node = parse_alt()
            if peek() != ')':
                raise ValueError("unbalanced parenthesis")
            pos += 1
            return node
        if c == '[':
            pos += 1
            return parse_class()
        if c == '.':
            pos += 1
            return ('pred', lambda x: x != '\n')
        if c == '\\':
            pos += 1
            if pos >= n:
                raise ValueError("trailing backslash")
            lit = p[pos]
            pos += 1
            return char_pred(lit)
        if c in '*+?':
            raise ValueError("nothing to repeat")
        if c == ')':
            raise ValueError("unbalanced parenthesis")
        pos += 1
        return char_pred(c)

    def parse_class():
        nonlocal pos
        neg = False
        if peek() == '^':
            neg = True
            pos += 1
        chars = set()
        ranges = []
        first = True

        def read_char():
            nonlocal pos
            if pos >= n:
                raise ValueError("unterminated character class")
            if p[pos] == '\\':
                pos += 1
                if pos >= n:
                    raise ValueError("unterminated character class")
            ch = p[pos]
            pos += 1
            return ch

        while True:
            if pos >= n:
                raise ValueError("unterminated character class")
            if p[pos] == ']' and not first:
                pos += 1
                break
            lo = read_char()
            if pos + 1 < n and p[pos] == '-' and p[pos + 1] != ']':
                pos += 1
                hi = read_char()
                if ord(hi) < ord(lo):
                    raise ValueError("bad character range")
                ranges.append((lo, hi))
            else:
                chars.add(lo)
            first = False

        def pred(x, chars=frozenset(chars), ranges=tuple(ranges), neg=neg):
            inside = x in chars or any(lo <= x <= hi for lo, hi in ranges)
            return inside != neg

        return ('pred', pred)

    tree = parse_alt()
    if pos != n:
        raise ValueError("unbalanced parenthesis")
    return tree


class _NFA:
    """States: ('p', pred, out) consumes one char; ('s', [outs]) epsilon split;
    ('acc',) accepting state."""

    def __init__(self, tree):
        self.states = []
        self.accept = self._new(('acc',))
        self.start = self._comp(tree, self.accept)

    def _new(self, st):
        self.states.append(st)
        return len(self.states) - 1

    def _comp(self, node, nxt):
        kind = node[0]
        if kind == 'pred':
            return self._new(('p', node[1], nxt))
        if kind == 'cat':
            cur = nxt
            for child in reversed(node[1]):
                cur = self._comp(child, cur)
            return cur
        if kind == 'alt':
            starts = [self._comp(c, nxt) for c in node[1]]
            return self._new(('s', starts))
        if kind == 'opt':
            s = self._comp(node[1], nxt)
            return self._new(('s', [s, nxt]))
        if kind == 'star':
            loop = self._new(('s', [nxt]))
            body = self._comp(node[1], loop)
            self.states[loop] = ('s', [body, nxt])
            return loop
        if kind == 'plus':
            loop = self._new(('s', [nxt]))
            body = self._comp(node[1], loop)
            self.states[loop] = ('s', [body, nxt])
            return body
        raise ValueError("unknown node")

    def _closure(self, idxs):
        seen = set()
        stack = list(idxs)
        while stack:
            i = stack.pop()
            if i in seen:
                continue
            seen.add(i)
            st = self.states[i]
            if st[0] == 's':
                stack.extend(st[1])
        return seen

    def fullmatch(self, s):
        cur = self._closure([self.start])
        for ch in s:
            nxt = []
            for i in cur:
                st = self.states[i]
                if st[0] == 'p' and st[1](ch):
                    nxt.append(st[2])
            if not nxt:
                return False
            cur = self._closure(nxt)
        return self.accept in cur


def fullmatch(pattern: str, s: str) -> bool:
    tree = _parse(pattern)
    return _NFA(tree).fullmatch(s)
