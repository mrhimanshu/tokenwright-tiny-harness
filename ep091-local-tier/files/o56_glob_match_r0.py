def _parse(pattern: str) -> list:
    """Convert a pattern to tokens.

    Tokens are tuples:
      ("star",), ("any",), ("lit", char), ("set", negated, [(lo, hi), ...])
    """
    tokens = []
    i = 0
    n = len(pattern)
    # Once a search for "]" fails, no later "[" can be closed either, unless
    # the only remaining "]" was skipped as a leading literal; so just search
    # each time for simplicity and correctness.
    while i < n:
        c = pattern[i]
        i += 1
        if c == "*":
            if not tokens or tokens[-1][0] != "star":
                tokens.append(("star",))
        elif c == "?":
            tokens.append(("any",))
        elif c == "[":
            start = i
            negated = start < n and pattern[start] == "!"
            if negated:
                start += 1
            # A "]" in the first position is a literal member, so the
            # closing bracket must come after at least one member.
            end = pattern.find("]", start + 1)
            if end == -1:
                tokens.append(("lit", "["))
                continue
            body = pattern[start:end]
            ranges = []
            k = 0
            while k < len(body):
                if k + 2 < len(body) and body[k + 1] == "-":
                    ranges.append((body[k], body[k + 2]))
                    k += 3
                else:
                    ranges.append((body[k], body[k]))
                    k += 1
            tokens.append(("set", negated, ranges))
            i = end + 1
        else:
            tokens.append(("lit", c))
    return tokens


def _match_one(token: tuple, ch: str) -> bool:
    kind = token[0]
    if kind == "any":
        return True
    if kind == "lit":
        return token[1] == ch
    if kind == "set":
        found = any(lo <= ch <= hi for lo, hi in token[2])
        return found != token[1]
    return False


def glob_match(pattern: str, name: str) -> bool:
    """Return True if name matches the whole glob pattern."""
    tokens = _parse(pattern)
    t = 0
    s = 0
    star_t = -1  # index of the most recent star token
    star_s = 0   # name position where that star's match currently ends

    while s < len(name):
        if t < len(tokens) and tokens[t][0] == "star":
            star_t = t
            star_s = s
            t += 1
        elif t < len(tokens) and _match_one(tokens[t], name[s]):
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
