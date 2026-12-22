import re
from functools import lru_cache


def _translate_set(pat: str, i: int, j: int) -> str:
    """Translate the set body pat[i:j] (without the brackets) to a regex."""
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
        # Remove empty (reversed) ranges, which are invalid in regexes.
        for k in range(len(chunks) - 1, 0, -1):
            if chunks[k - 1][-1] > chunks[k][0]:
                chunks[k - 1] = chunks[k - 1][:-1] + chunks[k][1:]
                del chunks[k]
        # Escape backslashes and literal hyphens; joining hyphens are ranges.
        stuff = '-'.join(
            s.replace('\\', r'\\').replace('-', r'\-') for s in chunks
        )
    # Escape set operations (&&, ~~ and ||).
    stuff = re.sub(r'([&~|])', r'\\\1', stuff)
    if not stuff:
        return '(?!)'  # empty set: never matches
    if stuff == '!':
        return '.'  # negated empty set: matches any character
    if stuff[0] == '!':
        stuff = '^' + stuff[1:]
    elif stuff[0] in ('^', '['):
        stuff = '\\' + stuff
    return f'[{stuff}]'


@lru_cache(maxsize=256)
def _compile(pat: str):
    # segments[0] is the text before the first '*'; each later entry
    # is the fixed text following a (compressed) run of '*'.
    segments = [[]]
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i += 1
        if c == '*':
            if len(segments) == 1 or segments[-1]:
                segments.append([])
        elif c == '?':
            segments[-1].append('.')
        elif c == '[':
            j = i
            if j < n and pat[j] == '!':
                j += 1
            if j < n and pat[j] == ']':
                j += 1
            while j < n and pat[j] != ']':
                j += 1
            if j >= n:
                segments[-1].append('\\[')
            else:
                segments[-1].append(_translate_set(pat, i, j))
                i = j + 1
        else:
            segments[-1].append(re.escape(c))

    parts = [''.join(s) for s in segments]
    out = [parts[0]]
    if len(parts) > 1:
        # The leftmost match of each middle segment is always sufficient,
        # so atomic groups are safe and avoid catastrophic backtracking.
        for p in parts[1:-1]:
            out.append(f'(?>.*?{p})')
        out.append('.*' + parts[-1])
    return re.compile(r'(?s:' + ''.join(out) + r')\Z')


def match(name: str, pat: str) -> bool:
    return _compile(pat).match(name) is not None
