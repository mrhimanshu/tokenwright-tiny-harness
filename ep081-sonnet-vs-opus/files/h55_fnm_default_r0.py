import re


def _translate(pat):
    """Translate a shell-style pattern to a regex, following the
    Python 3.11 fnmatch.translate semantics."""
    STAR = object()
    res = []
    add = res.append
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i = i + 1
        if c == '*':
            # compress consecutive '*' into one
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
                    # Remove empty ranges -- invalid in RE.
                    for k in range(len(chunks) - 1, 0, -1):
                        if chunks[k - 1][-1] > chunks[k][0]:
                            chunks[k - 1] = chunks[k - 1][:-1] + chunks[k][1:]
                            del chunks[k]
                    # Escape backslashes and hyphens for set difference (--).
                    stuff = '-'.join(
                        s.replace('\\', r'\\').replace('-', r'\-')
                        for s in chunks
                    )
                # Escape set operations (&&, ~~ and ||).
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

    out = []
    for item in res:
        if item is STAR:
            out.append('.*')
        else:
            out.append(item)
    return r'(?s:%s)\Z' % ''.join(out)


def match(name: str, pat: str) -> bool:
    """Case-sensitive shell-style match of the whole name, equivalent
    to fnmatch.fnmatchcase(name, pat) in Python 3.11."""
    return re.compile(_translate(pat)).match(name) is not None
