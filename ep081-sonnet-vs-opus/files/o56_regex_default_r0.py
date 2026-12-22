def _parse(p):
    """Compile pattern to an NFA: (eps, trans, start, end)."""
    n = len(p)
    pos = 0
    eps = []    # eps[state] -> list of states
    trans = []  # trans[state] -> None or (predicate, target)

    def new():
        eps.append([])
        trans.append(None)
        return len(eps) - 1

    def char_atom(pred):
        a, b = new(), new()
        trans[a] = (pred, b)
        return a, b

    def alternation():
        nonlocal pos
        start, end = new(), new()
        while True:
            a, b = sequence()
            eps[start].append(a)
            eps[b].append(end)
            if pos < n and p[pos] == '|':
                pos += 1
                continue
            return start, end

    def sequence():
        nonlocal pos
        start = cur = new()
        while pos < n and p[pos] not in '|)':
            a, b = atom()
            if pos < n and p[pos] in '*+?':
                q = p[pos]
                pos += 1
                s, e = new(), new()
                eps[s].append(a)
                eps[b].append(e)
                if q != '+':
                    eps[s].append(e)
                if q != '?':
                    eps[b].append(a)
                a, b = s, e
                # A lazy marker does not change what a full match accepts.
                if pos < n and p[pos] == '?':
                    pos += 1
                if pos < n and p[pos] in '*+?':
                    raise ValueError("multiple repeat")
            eps[cur].append(a)
            cur = b
        return start, cur

    def atom():
        nonlocal pos
        c = p[pos]
        pos += 1
        if c == '(':
            frag = alternation()
            if pos >= n or p[pos] != ')':
                raise ValueError("missing )")
            pos += 1
            return frag
        if c == '[':
            return char_atom(char_class())
        if c == '.':
            # Same as re's default: any character except newline.
            return char_atom(lambda ch: ch != '\n')
        if c in '*+?':
            raise ValueError("nothing to repeat")
        if c == '\\':
            if pos >= n:
                raise ValueError("trailing backslash")
            c = p[pos]
            pos += 1
        return char_atom(lambda ch, c=c: ch == c)

    def class_char():
        nonlocal pos
        if pos >= n:
            raise ValueError("unterminated character class")
        c = p[pos]
        pos += 1
        if c == '\\':
            if pos >= n:
                raise ValueError("trailing backslash")
            c = p[pos]
            pos += 1
        return c

    def char_class():
        nonlocal pos
        negated = False
        if pos < n and p[pos] == '^':
            negated = True
            pos += 1
        ranges = []
        first = True
        while True:
            if pos >= n:
                raise ValueError("unterminated character class")
            # As in re, a ']' in first position is a literal.
            if p[pos] == ']' and not first:
                pos += 1
                break
            first = False
            lo = hi = class_char()
            # '-' forms a range unless it is last in the class.
            if pos + 1 < n and p[pos] == '-' and p[pos + 1] != ']':
                pos += 1
                hi = class_char()
                if hi < lo:
                    raise ValueError("bad character range")
            ranges.append((lo, hi))
        return lambda ch: any(lo <= ch <= hi for lo, hi in ranges) != negated

    start, end = alternation()
    if pos != n:
        raise ValueError("unbalanced parenthesis")
    return eps, trans, start, end


def fullmatch(pattern: str, s: str) -> bool:
    eps, trans, start, end = _parse(pattern)

    def closure(states):
        seen = set(states)
        stack = list(seen)
        while stack:
            for t in eps[stack.pop()]:
                if t not in seen:
                    seen.add(t)
                    stack.append(t)
        return seen

    current = closure([start])
    for ch in s:
        moved = set()
        for st in current:
            tr = trans[st]
            if tr is not None and tr[0](ch):
                moved.add(tr[1])
        if not moved:
            return False
        current = closure(moved)
    return end in current
