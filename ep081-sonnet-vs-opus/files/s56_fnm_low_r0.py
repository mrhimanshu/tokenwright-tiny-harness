import re
from functools import lru_cache

_STAR = object()


def _parse_set(pat: str, i: int, j: int) -> str:
    """Translate the set body pat[i:j] (between the brackets) to a regex."""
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
        # Remove empty ranges, which are invalid in a regex.
        for k in range(len(chunks) - 1, 0, -1):
            if chunks[k - 1][-1] > chunks[k][0]:
                chunks[k - 1] = chunks[k - 1][:-1] + chunks[k][1:]
                del chunks[k]
        # Escape backslashes and literal hyphens.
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
    res = []
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i += 1
        if c == '*':
            if not res or res[-1] is not _STAR:
                res.append(_STAR)
        elif c == '?':
            res.append('.')
        elif c == '[':
            j = i
            if j < n and pat[j] == '!':
                j += 1
            if j < n and pat[j] == ']':
                j += 1
            while j < n and pat[j] != ']':
                j += 1
            if j >= n:
                res.append(r'\[')
            else:
                res.append(_parse_set(pat, i, j))
                i = j + 1
        else:
            res.append(re.escape(c))
    return res


@lru_cache(maxsize=32768)
def _compile(pat: str) -> re.Pattern:
    tokens = _tokenize(pat)
    i, n = 0, len(tokens)
    res = []

    # Fixed prefix before the first star.
    while i < n and tokens[i] is not _STAR:
        res.append(tokens[i])
        i += 1

    # Each iteration handles a star and the fixed segment following it.
    while i < n:
        i += 1
        if i == n:
            res.append('.*')
            break
        fixed = []
        while i < n and tokens[i] is not _STAR:
            fixed.append(tokens[i])
            i += 1
        segment = ''.join(fixed)
        if i == n:
            res.append('.*' + segment)
        else:
            # Take the earliest match of the segment and never backtrack.
            res.append(f'(?>.*?{segment})')

    return re.compile(''.join(res), re.DOTALL)


def match(name: str, pat: str) -> bool:
    return _compile(pat).fullmatch(name) is not None
