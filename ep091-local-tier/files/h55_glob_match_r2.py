"""Glob-style whole-string pattern matching.

Supported syntax:
  *        any run of characters (including none)
  ?        exactly one character
  [abc]    one character in the set
  [a-f]    one character in the range
  [!abc]   one character not in the set
  "]" directly after "[" or "[!" is a literal set member
  "[" with no closing "]" is a literal "["
  everything else matches itself, case-sensitively
"""


def _parse_pattern(pattern: str):
    """Compile the pattern into a list of tokens.

    Token forms:
      ('lit', ch)                 match exactly ch
      ('any',)                    match any single character
      ('star',)                   match any run of characters
      ('set', negate, items)      items is a list of (lo, hi) inclusive ranges
    """
    tokens = []
    n = len(pattern)
    i = 0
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
            negate = False
            if j < n and pattern[j] == '!':
                negate = True
                j += 1
            start = j
            # A ']' right after '[' or '[!' is a literal member.
            if j < n and pattern[j] == ']':
                j += 1
            while j < n and pattern[j] != ']':
                j += 1
            if j >= n:
                # No closing bracket: treat '[' as a literal character.
                tokens.append(('lit', '['))
                i += 1
                continue
            contents = pattern[start:j]
            items = []
            k = 0
            m = len(contents)
            while k < m:
                if k + 2 < m and contents[k + 1] == '-':
                    items.append((contents[k], contents[k + 2]))
                    k += 3
                else:
                    items.append((contents[k], contents[k]))
                    k += 1
            tokens.append(('set', negate, items))
            i = j + 1
        else:
            tokens.append(('lit', c))
            i += 1
    return tokens


def _char_matches(token, ch: str) -> bool:
    kind = token[0]
    if kind == 'lit':
        return ch == token[1]
    if kind == 'any':
        return True
    # kind == 'set'
    _, negate, items = token
    in_set = any(lo <= ch <= hi for lo, hi in items)
    return in_set != negate


def glob_match(pattern: str, name: str) -> bool:
    """Return True if `name` matches the whole `pattern`."""
    tokens = _parse_pattern(pattern)
    m = len(tokens)
    n = len(name)

    # match[t][k] is True if tokens[t:] can match name[k:].
    match = [[False] * (n + 1) for _ in range(m + 1)]
    match[m][n] = True

    for t in range(m - 1, -1, -1):
        tok = tokens[t]
        row = match[t]
        nxt = match[t + 1]
        if tok[0] == 'star':
            # Star either consumes nothing (advance token) or one char (stay on star).
            for k in range(n, -1, -1):
                row[k] = nxt[k] or (k < n and row[k + 1])
        else:
            for k in range(n - 1, -1, -1):
                row[k] = _char_matches(tok, name[k]) and nxt[k + 1]
            row[n] = False

    return match[0][0]
