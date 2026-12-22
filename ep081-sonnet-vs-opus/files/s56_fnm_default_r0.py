"""Case-sensitive shell-style matching, equivalent to 3.11's fnmatchcase."""
import re

_STAR = object()


def _any_char(ch: str) -> bool:
    return True


def _no_char(ch: str) -> bool:
    return False


def _literal(expected: str):
    return lambda ch: ch == expected


def _parse_set(pat: str, i: int, j: int):
    """Build a one-character predicate for the set body pat[i:j]."""
    if "-" not in pat[i:j]:
        stuff = pat[i:j].replace("\\", r"\\")
    else:
        chunks = []
        k = i + 2 if pat[i] == "!" else i + 1
        while True:
            k = pat.find("-", k, j)
            if k < 0:
                break
            chunks.append(pat[i:k])
            i = k + 1
            k = k + 3
        chunk = pat[i:j]
        if chunk:
            chunks.append(chunk)
        else:
            chunks[-1] += "-"
        # Remove empty ranges, which are invalid in a regular expression.
        for k in range(len(chunks) - 1, 0, -1):
            if chunks[k - 1][-1] > chunks[k][0]:
                chunks[k - 1] = chunks[k - 1][:-1] + chunks[k][1:]
                del chunks[k]
        # Escape backslashes and literal hyphens; joining hyphens form ranges.
        stuff = "-".join(
            s.replace("\\", r"\\").replace("-", r"\-") for s in chunks
        )

    # Escape characters that could be read as set operations.
    stuff = re.sub(r"([&~|])", r"\\\1", stuff)

    if not stuff:
        return _no_char
    if stuff == "!":
        return _any_char
    if stuff[0] == "!":
        stuff = "^" + stuff[1:]
    elif stuff[0] in ("^", "["):
        stuff = "\\" + stuff
    regex = re.compile(f"[{stuff}]")
    return lambda ch: regex.fullmatch(ch) is not None


def _tokenize(pat: str) -> list:
    tokens = []
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i += 1
        if c == "*":
            if not tokens or tokens[-1] is not _STAR:
                tokens.append(_STAR)
        elif c == "?":
            tokens.append(_any_char)
        elif c == "[":
            j = i
            if j < n and pat[j] == "!":
                j += 1
            if j < n and pat[j] == "]":
                j += 1
            while j < n and pat[j] != "]":
                j += 1
            if j >= n:
                tokens.append(_literal("["))
            else:
                tokens.append(_parse_set(pat, i, j))
                i = j + 1
        else:
            tokens.append(_literal(c))
    return tokens


def match(name: str, pat: str) -> bool:
    """Return True if the whole of name matches the shell pattern pat."""
    tokens = _tokenize(pat)
    n, m = len(name), len(tokens)
    s = t = 0
    star_t = -1  # Index of the most recent star token.
    star_s = 0   # Position in name where that star's run currently ends.

    while s < n:
        if t < m and tokens[t] is _STAR:
            star_t, star_s = t, s
            t += 1
        elif t < m and tokens[t](name[s]):
            s += 1
            t += 1
        elif star_t >= 0:
            star_s += 1
            s = star_s
            t = star_t + 1
        else:
            return False

    while t < m and tokens[t] is _STAR:
        t += 1
    return t == m
