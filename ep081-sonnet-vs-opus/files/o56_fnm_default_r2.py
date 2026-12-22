import re
from functools import lru_cache

_STAR = object()


def _translate(pat: str) -> str:
    parts = []
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i += 1
        if c == '*':
            # Compress consecutive stars into one.
            if not parts or parts[-1] is not _STAR:
                parts.append(_STAR)
        elif c == '?':
            parts.append('.')
        elif c == '[':
            j = i
            if j < n and pat[j] == '!':
                j += 1
            if j < n and pat[j] == ']':
                j += 1
            while j < n and pat[j] != ']':
                j += 1
            if j >= n:
                parts.append('\\[')
                continue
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
                    k += 3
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
                stuff = '-'.join(
                    s.replace('\\', r'\\').replace('-', r'\-')
                    for s in chunks
                )
            # Escape set operations (&&, ~~ and ||).
            stuff = re.sub(r'([&~|])', r'\\\1', stuff)
            i = j + 1
            if not stuff:
                parts.append('(?!)')  # empty set: never matches
            elif stuff == '!':
                parts.append('.')  # negated empty set: any character
            else:
                if stuff[0] == '!':
                    stuff = '^' + stuff[1:]
                elif stuff[0] in ('^', '['):
                    stuff = '\\' + stuff
                parts.append('[' + stuff + ']')
        else:
            parts.append(re.escape(c))

    # Split into fixed segments separated by stars.
    segments = [[]]
    for p in parts:
        if p is _STAR:
            segments.append([])
        else:
            segments[-1].append(p)
    fixed = [''.join(s) for s in segments]

    res = fixed[0]
    if len(fixed) > 1:
        # The leftmost match of each middle segment suffices, so atomic
        # groups avoid exponential backtracking.
        for seg in fixed[1:-1]:
            res += '(?>.*?' + seg + ')'
        res += '.*' + fixed[-1]
    return '(?s:' + res + r')\Z'


@lru_cache(maxsize=1024)
def _compile(pat: str):
    return re.compile(_translate(pat)).match


def match(name: str, pat: str) -> bool:
    return _compile(pat)(name) is not None
