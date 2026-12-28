"""Glob-style whole-string pattern matching.

Supported syntax:
    *       any run of characters (including none)
    ?       exactly one character
    [abc]   one character from the set
    [a-f]   one character from a range
    [!abc]  one character NOT in the set
    ]       literal member when it immediately follows "[" or "[!"
    [       literal when no closing "]" exists
Everything else matches itself, case-sensitively.
"""


def _parse_set_content(content):
    """Turn the body of a bracket expression into a list of (lo, hi) char ranges."""
    ranges = []
    p = 0
    n = len(content)
    while p < n:
        if p + 2 < n and content[p + 1] == '-':
            lo, hi = content[p], content[p + 2]
            ranges.append((lo, hi))
            p += 3
        else:
            ranges.append((content[p], content[p]))
            p += 1
    return ranges


def _tokenize(pattern):
    tokens = []
    i = 0
    n = len(pattern)
    while i < n:
        c = pattern[i]
        if c == '*':
            tokens.append(('star',))
            i += 1
        elif c == '?':
            tokens.append(('any',))
            i += 1
        elif c == '[':
            j = i + 1
            negated = False
            if j < n and pattern[j] == '!':
                negated = True
                j += 1
            start = j
            k = j
            # A ']' right after '[' or '[!' is a literal member of the set.
            if k < n and pattern[k] == ']':
                k += 1
            while k < n and pattern[k] != ']':
                k += 1
            if k >= n:
                # No closing bracket: '[' is an ordinary literal.
                tokens.append(('lit', '['))
                i += 1
            else:
                ranges = _parse_set_content(pattern[start:k])
                tokens.append(('set', negated, ranges))
                i = k + 1
        else:
            tokens.append(('lit', c))
            i += 1
    return tokens


def _token_matches_char(token, ch):
    kind = token[0]
    if kind == 'any':
        return True
    if kind == 'lit':
        return ch == token[1]
    if kind == 'set':
        _, negated, ranges = token
        inside = any(lo <= ch <= hi for lo, hi in ranges)
        return inside != negated
    return False


def glob_match(pattern: str, name: str) -> bool:
    """Return True if `name` matches the whole glob `pattern`."""
    tokens = _tokenize(pattern)
    n = len(name)

    # `positions` = set of indices into `name` reachable after consuming
    # the tokens processed so far.
    positions = {0}
    for token in tokens:
        if not positions:
            return False
        if token[0] == 'star':
            # A star can absorb any run starting from any reachable position.
            start = min(positions)
            positions = set(range(start, n + 1))
        else:
            new_positions = set()
            for p in positions:
                if p < n and _token_matches_char(token, name[p]):
                    new_positions.add(p + 1)
            positions = new_positions

    return n in positions
