def _parse(pattern: str):
    """Convert a glob pattern into a list of tokens.

    Token kinds:
      ('star',)                  -> matches any run of characters
      ('any',)                   -> matches exactly one character
      ('char', c)                -> matches the literal character c
      ('set', negated, ranges)   -> bracket expression; ranges is a list of (lo, hi)
    """
    tokens = []
    i = 0
    n = len(pattern)
    while i < n:
        c = pattern[i]
        if c == '*':
            tokens.append(('star',))
        elif c == '?':
            tokens.append(('any',))
        elif c == '[':
            j = i + 1
            negated = False
            if j < n and pattern[j] == '!':
                negated = True
                j += 1
            start = j
            # A ']' immediately after '[' or '[!' is a literal member.
            if j < n and pattern[j] == ']':
                j += 1
            while j < n and pattern[j] != ']':
                j += 1
            if j >= n:
                # No closing ']': '[' is a literal character.
                tokens.append(('char', '['))
            else:
                body = pattern[start:j]
                ranges = []
                k = 0
                while k < len(body):
                    if k + 2 < len(body) and body[k + 1] == '-':
                        ranges.append((body[k], body[k + 2]))
                        k += 3
                    else:
                        ranges.append((body[k], body[k]))
                        k += 1
                tokens.append(('set', negated, ranges))
                i = j + 1
                continue
        else:
            tokens.append(('char', c))
        i += 1
    return tokens


def _token_matches_char(tok, ch: str) -> bool:
    kind = tok[0]
    if kind == 'any':
        return True
    if kind == 'char':
        return tok[1] == ch
    if kind == 'set':
        _, negated, ranges = tok
        in_set = any(lo <= ch <= hi for lo, hi in ranges)
        return in_set != negated
    return False


def glob_match(pattern: str, name: str) -> bool:
    """Return True if `name` matches the whole glob `pattern`."""
    tokens = _parse(pattern)
    n = len(name)

    # cur[j] is True if the tokens processed so far match name[:j].
    cur = [False] * (n + 1)
    cur[0] = True

    for tok in tokens:
        nxt = [False] * (n + 1)
        if tok[0] == 'star':
            # '*' can absorb any number of characters: nxt[j] is True if
            # cur[k] is True for some k <= j.
            seen = False
            for j in range(n + 1):
                seen = seen or cur[j]
                nxt[j] = seen
        else:
            for j in range(n):
                if cur[j] and _token_matches_char(tok, name[j]):
                    nxt[j + 1] = True
        cur = nxt
        if not any(cur):
            return False

    return cur[n]
