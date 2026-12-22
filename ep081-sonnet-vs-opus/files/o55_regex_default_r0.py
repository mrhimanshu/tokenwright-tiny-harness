def fullmatch(pattern: str, s: str) -> bool:
    # ---------------- Parser ----------------
    pos = 0
    n = len(pattern)

    def peek():
        return pattern[pos] if pos < n else None

    def parse_alt():
        nonlocal pos
        branches = [parse_concat()]
        while peek() == '|':
            pos += 1
            branches.append(parse_concat())
        if len(branches) == 1:
            return branches[0]
        return ('alt', branches)

    def parse_concat():
        items = []
        while pos < n and peek() not in '|)':
            items.append(parse_repeat())
        if not items:
            return ('empty',)
        if len(items) == 1:
            return items[0]
        return ('cat', items)

    def parse_repeat():
        nonlocal pos
        node = parse_atom()
        while pos < n and peek() in '*+?':
            op = pattern[pos]
            pos += 1
            node = ({'*': 'star', '+': 'plus', '?': 'quest'}[op], node)
        return node

    def parse_class():
        nonlocal pos
        # pos is just after '['
        neg = False
        if peek() == '^':
            neg = True
            pos += 1
        items = []  # list of (lo, hi)
        first = True
        while pos < n:
            c = pattern[pos]
            if c == ']' and not first:
                pos += 1
                break
            first = False
            if c == '\\' and pos + 1 < n:
                lo = pattern[pos + 1]
                pos += 2
            else:
                lo = c
                pos += 1
            # range?
            if (pos + 1 < n and pattern[pos] == '-' and pattern[pos + 1] != ']'):
                pos += 1
                if pattern[pos] == '\\' and pos + 1 < n:
                    hi = pattern[pos + 1]
                    pos += 2
                else:
                    hi = pattern[pos]
                    pos += 1
                items.append((lo, hi))
            else:
                items.append((lo, lo))
        return ('m', ('class', neg, tuple(items)))

    def parse_atom():
        nonlocal pos
        c = pattern[pos]
        if c == '(':
            pos += 1
            if pattern.startswith('?:', pos):
                pos += 2
            node = parse_alt()
            if peek() == ')':
                pos += 1
            return node
        if c == '[':
            pos += 1
            return parse_class()
        if c == '.':
            pos += 1
            return ('m', ('any',))
        if c == '\\' and pos + 1 < n:
            pos += 2
            return ('m', ('lit', pattern[pos - 1]))
        pos += 1
        return ('m', ('lit', c))

    ast = parse_alt()
    while pos < n:  # stray ')' — treat as literal continuation (shouldn't happen for valid input)
        pos += 1

    # ---------------- NFA construction ----------------
    eps = []
    trans = []

    def new_state():
        eps.append([])
        trans.append([])
        return len(eps) - 1

    def build(node):
        t = node[0]
        if t == 'm':
            a, b = new_state(), new_state()
            trans[a].append((node[1], b))
            return a, b
        if t == 'empty':
            a = new_state()
            return a, a
        if t == 'cat':
            start, end = build(node[1][0])
            for sub in node[1][1:]:
                s2, e2 = build(sub)
                eps[end].append(s2)
                end = e2
            return start, end
        if t == 'alt':
            a, b = new_state(), new_state()
            for sub in node[1]:
                s2, e2 = build(sub)
                eps[a].append(s2)
                eps[e2].append(b)
            return a, b
        inner_s, inner_e = build(node[1])
        a, b = new_state(), new_state()
        eps[a].append(inner_s)
        eps[inner_e].append(b)
        if t in ('star', 'quest'):
            eps[a].append(b)
        if t in ('star', 'plus'):
            eps[inner_e].append(inner_s)
        return a, b

    start, accept = build(ast)

    def matches(m, ch):
        k = m[0]
        if k == 'lit':
            return ch == m[1]
        if k == 'any':
            return ch != '\n'
        _, neg, items = m
        found = False
        for lo, hi in items:
            if lo <= ch <= hi:
                found = True
                break
        return found != neg

    def closure(states):
        seen = set(states)
        stack = list(states)
        while stack:
            st = stack.pop()
            for nx in eps[st]:
                if nx not in seen:
                    seen.add(nx)
                    stack.append(nx)
        return seen

    current = closure([start])
    for ch in s:
        nxt = set()
        for st in current:
            for m, target in trans[st]:
                if matches(m, ch):
                    nxt.add(target)
        if not nxt:
            return False
        current = closure(nxt)
    return accept in current
