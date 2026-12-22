import re

_STAR = object()


def _compile_set(pat: str, i: int, j: int):
    """Return the regex for the set body pat[i:j] (brackets excluded)."""
    stuff = pat[i:j]
    if '-' not in stuff:
        stuff = stuff.replace('\\', r'\\')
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
        # Remove empty (reversed) ranges.
        for k in range(len(chunks) - 1, 0, -1):
            if chunks[k - 1][-1] > chunks[k][0]:
                chunks[k - 1] = chunks[k - 1][:-1] + chunks[k][1:]
                del chunks[k]
        stuff = '-'.join(s.replace('\\', r'\\').replace('-', r'\-')
                         for s in chunks)
    # Escape characters that could be read as regex set operations.
    stuff = re.sub(r'([&~|])', r'\\\1', stuff)
    if not stuff:
        return '(?!)'
    if stuff == '!':
        return '.'
    if stuff[0] == '!':
        stuff = '^' + stuff[1:]
    elif stuff[0] in ('^', '['):
        stuff = '\\' + stuff
    return f'[{stuff}]'


def _tokenize(pat: str) -> list:
    tokens = []
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i += 1
        if c == '*':
            if not tokens or tokens[-1] is not _STAR:
                tokens.append(_STAR)
            continue
        if c == '?':
            regex = '.'
        elif c == '[':
            j = i
            if j < n and pat[j] == '!':
                j += 1
            if j < n and pat[j] == ']':
                j += 1
            while j < n and pat[j] != ']':
                j += 1
            if j >= n:
                regex = r'\['
            else:
                regex = _compile_set(pat, i, j)
                i = j + 1
        else:
            regex = re.escape(c)
        tokens.append(re.compile(regex, re.DOTALL))
    return tokens


def match(name: str, pat: str) -> bool:
    tokens = _tokenize(pat)
    t = s = 0
    star_t = None
    star_s = 0
    while s < len(name):
        if t < len(tokens) and tokens[t] is _STAR:
            star_t = t
            star_s = s
            t += 1
        elif t < len(tokens) and tokens[t].fullmatch(name[s]):
            t += 1
            s += 1
        elif star_t is not None:
            # Let the most recent star absorb one more character.
            star_s += 1
            s = star_s
            t = star_t + 1
        else:
            return False
    while t < len(tokens) and tokens[t] is _STAR:
        t += 1
    return t == len(tokens)
