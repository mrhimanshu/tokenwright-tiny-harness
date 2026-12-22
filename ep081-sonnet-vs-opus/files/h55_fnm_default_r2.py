import re

_cache = {}


def _translate(pat):
    """Translate a shell-style pattern to a regex string (Python 3.11 fnmatch rules)."""
    res = []
    add = res.append
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i = i + 1
        if c == '*':
            # Consecutive stars collapse to one.
            if not res or res[-1] != '.*':
                add('.*')
        elif c == '?':
            add('.')
        elif c == '[':
            j = i
            if j < n and pat[j] == '!':
                j = j + 1
            if j < n and pat[j] == ']':
                j = j + 1
            while j < n and pat[j] != ']':
                j = j + 1
            if j >= n:
                # No closing bracket: '[' is a literal.
                add('\\[')
            else:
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
                    # Drop empty ranges (end lower than start).
                    for k in range(len(chunks) - 1, 0, -1):
                        if chunks[k - 1][-1] > chunks[k][0]:
                            chunks[k - 1] = chunks[k - 1][:-1] + chunks[k][1:]
                            del chunks[k]
                    stuff = '-'.join(
                        s.replace('\\', r'\\').replace('-', r'\-') for s in chunks
                    )
                # Escape regex set operations.
                stuff = re.sub(r'([&~|])', r'\\\1', stuff)
                i = j + 1
                if not stuff:
                    # Empty set: never matches.
                    add('(?!)')
                elif stuff == '!':
                    # Negated empty set: matches any one character.
                    add('.')
                else:
                    if stuff[0] == '!':
                        stuff = '^' + stuff[1:]
                    elif stuff[0] in ('^', '['):
                        stuff = '\\' + stuff
                    add('[' + stuff + ']')
        else:
            add(re.escape(c))
    return ''.join(res)


def match(name: str, pat: str) -> bool:
    """Case-sensitive shell-style match of the whole name, like fnmatch.fnmatchcase."""
    rx = _cache.get(pat)
    if rx is None:
        rx = re.compile(_translate(pat), re.DOTALL)
        _cache[pat] = rx
    return rx.fullmatch(name) is not None
