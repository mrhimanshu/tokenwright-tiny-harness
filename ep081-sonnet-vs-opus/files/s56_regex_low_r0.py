"""A small regular-expression engine based on Thompson NFA simulation."""


def _compile(pattern: str):
    """Compile pattern into (eps, edges, start, accept)."""
    eps = []    # eps[state] -> list of states reachable without input
    edges = []  # edges[state] -> None or (chars_ranges, negated, target)
    pos = 0
    n = len(pattern)

    def new_state():
        eps.append([])
        edges.append(None)
        return len(eps) - 1

    def atom_edge(ranges, negated):
        start, end = new_state(), new_state()
        edges[start] = (ranges, negated, end)
        return start, end

    def class_char():
        nonlocal pos
        if pattern[pos] == "\\":
            pos += 1
        if pos >= n:
            raise ValueError("unterminated character class")
        c = pattern[pos]
        pos += 1
        return c

    def char_class():
        nonlocal pos
        negated = False
        if pos < n and pattern[pos] == "^":
            negated = True
            pos += 1
        ranges = []
        first = True
        while pos < n and (pattern[pos] != "]" or first):
            first = False
            low = high = class_char()
            if pos + 1 < n and pattern[pos] == "-" and pattern[pos + 1] != "]":
                pos += 1
                high = class_char()
                if high < low:
                    raise ValueError("bad character range")
            ranges.append((low, high))
        if pos >= n:
            raise ValueError("unterminated character class")
        pos += 1  # consume ']'
        return atom_edge(ranges, negated)

    def atom():
        nonlocal pos
        c = pattern[pos]
        pos += 1
        if c == "(":
            frag = alternation()
            if pos >= n or pattern[pos] != ")":
                raise ValueError("missing )")
            pos += 1
            return frag
        if c == "[":
            return char_class()
        if c == ".":
            # Like Python's default, '.' does not match a newline.
            return atom_edge([("\n", "\n")], True)
        if c in "*+?":
            raise ValueError("nothing to repeat")
        if c == "\\":
            if pos >= n:
                raise ValueError("trailing backslash")
            c = pattern[pos]
            pos += 1
        return atom_edge([(c, c)], False)

    def repetition():
        nonlocal pos
        start, end = atom()
        while pos < n and pattern[pos] in "*+?":
            op = pattern[pos]
            pos += 1
            s, e = new_state(), new_state()
            eps[s].append(start)
            eps[end].append(e)
            if op != "+":
                eps[s].append(e)
            if op != "?":
                eps[end].append(start)
            start, end = s, e
        return start, end

    def concatenation():
        start = end = new_state()
        while pos < n and pattern[pos] not in "|)":
            s, e = repetition()
            eps[end].append(s)
            end = e
        return start, end

    def alternation():
        nonlocal pos
        branches = [concatenation()]
        while pos < n and pattern[pos] == "|":
            pos += 1
            branches.append(concatenation())
        if len(branches) == 1:
            return branches[0]
        start, end = new_state(), new_state()
        for s, e in branches:
            eps[start].append(s)
            eps[e].append(end)
        return start, end

    start, accept = alternation()
    if pos != n:
        raise ValueError("unbalanced )")
    return eps, edges, start, accept


def fullmatch(pattern: str, s: str) -> bool:
    """Return True if the whole of s matches pattern."""
    eps, edges, start, accept = _compile(pattern)

    def closure(states):
        stack = list(states)
        seen = set(stack)
        while stack:
            for nxt in eps[stack.pop()]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
        return seen

    current = closure([start])
    for ch in s:
        following = []
        for state in current:
            edge = edges[state]
            if edge is not None:
                ranges, negated, target = edge
                if any(low <= ch <= high for low, high in ranges) != negated:
                    following.append(target)
        if not following:
            return False
        current = closure(following)
    return accept in current
