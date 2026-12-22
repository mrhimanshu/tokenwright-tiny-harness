import re


def _set_to_regex(pat: str, i: int, j: int) -> str:
    """Translate the set body pat[i:j] (between brackets) as Python 3.11 does."""
    stuff = pat[i:j]
    if "-" not in stuff:
        stuff = stuff.replace("\\", r"\\")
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
        # Remove empty (reversed) ranges.
        for k in range(len(chunks) - 1, 0, -1):
            if chunks[k - 1][-1] > chunks[k][0]:
                chunks[k - 1] = chunks[k - 1][:-1] + chunks[k][1:]
                del chunks[k]
        # Escape backslashes and literal hyphens; join with range hyphens.
        stuff = "-".join(
            s.replace("\\", r"\\").replace("-", r"\-") for s in chunks
        )

    # Escape characters that could be read as set operations.
    stuff = re.sub(r"([&~|])", r"\\\1", stuff)

    if not stuff:
        return "(?!)"  # Empty set: never matches.
    if stuff == "!":
        return "."  # Negated empty set: matches any character.
    if stuff[0] == "!":
        stuff = "^" + stuff[1:]
    elif stuff[0] in ("^", "["):
        stuff = "\\" + stuff
    return f"[{stuff}]"


def _tokenize(pat: str) -> list:
    """Return a list of tokens: None for '*', else a one-character regex."""
    tokens = []
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i += 1
        if c == "*":
            # Consecutive stars are equivalent to one.
            if not tokens or tokens[-1] is not None:
                tokens.append(None)
            continue
        if c == "?":
            regex = "."
        elif c == "[":
            j = i
            if j < n and pat[j] == "!":
                j += 1
            if j < n and pat[j] == "]":
                j += 1
            while j < n and pat[j] != "]":
                j += 1
            if j >= n:
                regex = r"\["
            else:
                regex = _set_to_regex(pat, i, j)
                i = j + 1
        else:
            regex = re.escape(c)
        tokens.append(re.compile(regex, re.DOTALL))
    return tokens


def match(name: str, pat: str) -> bool:
    """Case-sensitive shell-style match of the whole name against pat."""
    tokens = _tokenize(pat)
    s = t = 0
    star = -1  # Index of the most recent '*' token.
    resume = 0  # Position in name where that star's run currently ends.

    while s < len(name):
        if t < len(tokens) and tokens[t] is None:
            star = t
            resume = s
            t += 1
        elif t < len(tokens) and tokens[t].match(name, s):
            s += 1
            t += 1
        elif star >= 0:
            # Let the last star absorb one more character and retry.
            resume += 1
            s = resume
            t = star + 1
        else:
            return False

    # Only a trailing star can match the empty remainder.
    return all(token is None for token in tokens[t:])
