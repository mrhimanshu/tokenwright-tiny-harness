"""A small regular-expression engine based on Thompson NFA simulation.

Supported syntax: literals, '.', classes ([abc], [a-z], [^...]), the postfix
operators '*', '+', '?', grouping '( )', alternation '|' and '\\' escapes.
As in Python's re module, '.' does not match a newline.
"""


class _Compiler:
    """Parse a pattern and build its NFA in a single pass.

    Each parsing method returns a fragment (start_state, end_state).
    """

    def __init__(self, pattern):
        self.pattern = pattern
        self.pos = 0
        self.eps = []    # state -> list of epsilon successors
        self.edges = []  # state -> (predicate, successor) or None

    def new_state(self):
        self.eps.append([])
        self.edges.append(None)
        return len(self.eps) - 1

    def peek(self):
        if self.pos < len(self.pattern):
            return self.pattern[self.pos]
        return ""

    def take(self):
        if self.pos >= len(self.pattern):
            raise ValueError("unexpected end of pattern")
        char = self.pattern[self.pos]
        self.pos += 1
        return char

    def compile(self):
        start, end = self.alternation()
        if self.pos != len(self.pattern):
            raise ValueError("unbalanced parenthesis")
        return start, end

    def alternation(self):
        branches = [self.sequence()]
        while self.peek() == "|":
            self.pos += 1
            branches.append(self.sequence())
        if len(branches) == 1:
            return branches[0]
        start, end = self.new_state(), self.new_state()
        for first, last in branches:
            self.eps[start].append(first)
            self.eps[last].append(end)
        return start, end

    def sequence(self):
        start = end = self.new_state()
        while self.peek() not in ("", "|", ")"):
            first, last = self.repetition()
            self.eps[end].append(first)
            end = last
        return start, end

    def repetition(self):
        first, last = self.atom()
        op = self.peek()
        if op not in ("*", "+", "?"):
            return first, last
        self.pos += 1
        start, end = self.new_state(), self.new_state()
        self.eps[start].append(first)
        self.eps[last].append(end)
        if op != "+":
            self.eps[start].append(end)
        if op != "?":
            self.eps[last].append(first)
        # A lazy marker does not change which whole strings match.
        if self.peek() == "?":
            self.pos += 1
        if self.peek() in ("*", "+", "?"):
            raise ValueError("multiple repeat")
        return start, end

    def atom(self):
        char = self.take()
        if char == "(":
            fragment = self.alternation()
            if self.take() != ")":
                raise ValueError("missing )")
            return fragment
        if char in ("*", "+", "?"):
            raise ValueError("nothing to repeat")
        if char == ".":
            predicate = lambda c: c != "\n"
        elif char == "[":
            predicate = self.char_class()
        else:
            if char == "\\":
                char = self.take()
            predicate = char.__eq__
        start, end = self.new_state(), self.new_state()
        self.edges[start] = (predicate, end)
        return start, end

    def class_char(self):
        char = self.take()
        if char == "\\":
            char = self.take()
        return char

    def char_class(self):
        negated = self.peek() == "^"
        if negated:
            self.pos += 1
        ranges = []
        # A ']' in the first position is a literal, as in Python.
        first = True
        while first or self.peek() != "]":
            first = False
            low = high = self.class_char()
            if (self.peek() == "-"
                    and self.pattern[self.pos + 1:self.pos + 2] not in ("", "]")):
                self.pos += 1
                high = self.class_char()
                if high < low:
                    raise ValueError("bad character range")
            ranges.append((low, high))
        self.pos += 1  # closing ']'

        def predicate(c):
            return any(lo <= c <= hi for lo, hi in ranges) != negated

        return predicate


def fullmatch(pattern: str, s: str) -> bool:
    """Return True if the whole of s matches pattern."""
    nfa = _Compiler(pattern)
    start, accept = nfa.compile()
    eps, edges = nfa.eps, nfa.edges

    def closure(states):
        seen = set(states)
        stack = list(seen)
        while stack:
            for nxt in eps[stack.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    current = closure([start])
    for char in s:
        moved = []
        for state in current:
            edge = edges[state]
            if edge is not None and edge[0](char):
                moved.append(edge[1])
        if not moved:
            return False
        current = closure(moved)
    return accept in current
