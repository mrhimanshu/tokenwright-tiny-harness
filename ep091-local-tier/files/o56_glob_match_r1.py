def _parse(pattern: str) -> list:
    """Convert a pattern into a list of tokens.

    Tokens are tuples:
      ("star",)                    any run of characters
      ("any",)                     exactly one character
      ("lit", ch)                  the character ch
      ("set", negated, ranges)     ranges is a list of (lo, hi) pairs
    """
    tokens = []
    i = 0
    n = len(pattern)
    while i < n:
        c = pattern[i]
        if c == "*":
            if not tokens or tokens[-1][0] != "star":
                tokens.append(("star",))
            i += 1
        elif c == "?":
            tokens.append(("any",))
            i += 1
        elif c == "[":
            start = i + 1
            negated = start < n and pattern[start] == "!"
            if negated:
                start += 1
            # The first member may be a literal "]", so search after it.
            end = pattern.find("]", start + 1)
            if end == -1:
                tokens.append(("lit", "["))
                i += 1
            else:
                ranges = []
                j = start
                while j < end:
                    if j + 2 < end and pattern[j + 1] == "-":
                        ranges.append((pattern[j], pattern[j + 2]))
                        j += 3
                    else:
                        ranges.append((pattern[j], pattern[j]))
                        j += 1
                tokens.append(("set", negated, ranges))
                i = end + 1
        else:
            tokens.append(("lit", c))
            i += 1
    return tokens


def _matches_one(token: tuple, ch: str) -> bool:
    kind = token[0]
    if kind == "any":
        return True
    if kind == "lit":
        return token[1] == ch
    _, negated, ranges = token
    return any(lo <= ch <= hi for lo, hi in ranges) != negated


def glob_match(pattern: str, name: str) -> bool:
    """Return True if name matches the whole glob pattern."""
    tokens = _parse(pattern)
    t = 0
    s = 0
    star_t = -1  # index of the most recent star token
    star_s = 0   # position in name where that star's match currently ends

    while s < len(name):
        if t < len(tokens) and tokens[t][0] == "star":
            star_t = t
            star_s = s
            t += 1
        elif t < len(tokens) and _matches_one(tokens[t], name[s]):
            t += 1
            s += 1
        elif star_t != -1:
            # Let the most recent star absorb one more character.
            star_s += 1
            s = star_s
            t = star_t + 1
        else:
            return False

    while t < len(tokens) and tokens[t][0] == "star":
        t += 1
    return t == len(tokens)
