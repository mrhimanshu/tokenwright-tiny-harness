import re


def _translate(pat):
    """Translate a shell-style pattern to a regex, following Python 3.11's fnmatch.translate."""
    STAR = object()
    res = []
    add = res.append
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i = i + 1
        if c == '*':
            # Compress consecutive '*' into one.
            if (not res) or res[-1] is not STAR:
                add(STAR)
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
                    # Remove empty ranges (invalid in regex).
                    for k in range(len(chunks) - 1, 0, -1):
                        if chunks[k - 1][-1] > chunks[k][0]:
                            chunks[k - 1] = chunks[k - 1][:-1] + chunks[k][1:]
                            del chunks[k]
                    # Escape backslashes and hyphens for set difference;
                    # hyphens that form ranges are not escaped.
                    stuff = '-'.join(
                        s.replace('\\', r'\\').replace('-', r'\-')
                        for s in chunks
                    )
                # Escape regex set operations (&&, ~~, ||).
                stuff = re.sub(r'([&~|])', r'\\\1', stuff)
                i = j + 1
                if not stuff:
                    # Empty set: never matches.
                    add('(?!)')
                elif stuff == '!':
                    # Negated empty set: matches any character.
                    add('.')
                else:
                    if stuff[0] == '!':
                        stuff = '^' + stuff[1:]
                    elif stuff[0] in ('^', '['):
                        stuff = '\\' + stuff
                    add('[%s]' % stuff)
        else:
            add(re.escape(c))

    parts = ['.*' if x is STAR else x for x in res]
    return ''.join(parts)


def match(name: str, pat: str) -> bool:
    """Case-sensitive shell-style match of the whole name, like fnmatch.fnmatchcase."""
    regex = re.compile(_translate(pat), re.DOTALL)
    return regex.fullmatch(name) is not None
