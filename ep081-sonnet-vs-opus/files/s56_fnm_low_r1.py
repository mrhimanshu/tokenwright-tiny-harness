import re

_STAR = object()
_ANY = object()
_NEVER = object()


def _parse_set(pat: str, i: int, j: int):
    """Build a token for the set whose body is pat[i:j] (brackets excluded)."""
    body = pat[i:j]
    if '-' not in body:
        chunks = [body]
    else:
        chunks = []
        k = i + 2 if pat[i] == '!' else i + 1
        while True:
            k = pat.find('-', k, j)
            if k < 0:
                break
            chunks.append(pat[i:k])
            i = k + 1
            k = k + 3
        chunk = pat[i:j]
        if chunk:
            chunks.append(chunk)
        else:
            chunks[-1] += '-'
        # Remove empty ranges, which are invalid in a regular expression.
        for k in range(len(chunks) - 1, 0, -1):
            if chunks[k-1][-1] > chunks[k][0]:
                chunks[k-1] = chunks[k-1][:-1] + chunks[k][1:]
                del chunks[k]

    stuff = '-'.join(chunks)
    if not stuff:
        return _NEVER
    if stuff == '!':
        return _ANY

    negate = stuff[0] == '!'
    if negate:
        chunks[0] = chunks[0][1:]
    # Escape every literal character. The '-' joining chunks marks a range.
    inner = '-'.join(
        ''.join(re.escape(c) for c in chunk) for chunk in chunks
    )
    return re.compile('[' + ('^' if negate else '') + inner + ']')


def _tokenize(pat: str) -> list:
    tokens = []
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i += 1
        if c == '*':
            if not tokens or tokens[-1] is not _STAR:
                tokens.append(_STAR)
        elif c == '?':
            tokens.append(_ANY)
        elif c == '[':
            j = i
            if j < n and pat[j] == '!':
                j += 1
            if j < n and pat[j] == ']':
                j += 1
            while j < n and pat[j] != ']':
                j += 1
            if j >= n:
                tokens.append('[')
            else:
                tokens.append(_parse_set(pat, i, j))
                i = j + 1
        else:
            tokens.append(c)
    return tokens


def _matches_one(token, char: str) -> bool:
    if token is _ANY:
        return True
    if token is _NEVER:
        return False
    if isinstance(token, str):
        return token == char
    return token.match(char) is not None


def match(name: str, pat: str) -> bool:
    """Return True if the whole of name matches pat, case-sensitively."""
    tokens = _tokenize(pat)
    t = s = 0
    star_t = -1
    star_s = 0
    while s < len(name):
        if t < len(tokens) and tokens[t] is _STAR:
            star_t = t
            star_s = s
            t += 1
        elif t < len(tokens) and _matches_one(tokens[t], name[s]):
            t += 1
            s += 1
        elif star_t >= 0:
            # Let the most recent star absorb one more character.
            star_s += 1
            s = star_s
            t = star_t + 1
        else:
            return False
    while t < len(tokens) and tokens[t] is _STAR:
        t += 1
    return t == len(tokens)
