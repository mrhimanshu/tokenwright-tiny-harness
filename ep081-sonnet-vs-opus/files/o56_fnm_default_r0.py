import functools
import re


def _translate(pat: str) -> str:
    star = object()
    tokens = []
    i, n = 0, len(pat)
    while i < n:
        c = pat[i]
        i += 1
        if c == '*':
            # Compress consecutive stars into one.
            if not tokens or tokens[-1] is not star:
                tokens.append(star)
        elif c == '?':
            tokens.append('.')
        elif c == '[':
            j = i
            if j < n and pat[j] == '!':
                j += 1
            if j < n and pat[j] == ']':
                j += 1
            while j < n and pat[j] != ']':
                j += 1
            if j >= n:
                tokens.append('\\[')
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
                # Escape backslashes and literal hyphens, not range hyphens.
                stuff = '-'.join(
                    s.replace('\\', r'\\').replace('-', r'\-')
                    for s in chunks
                )
            # Escape regex set operations (&&, ~~ and ||).
            stuff = re.sub(r'([&~|])', r'\\\1', stuff)
            i = j + 1
            if not stuff:
                tokens.append('(?!)')  # empty set: never matches
            elif stuff == '!':
                tokens.append('.')  # negated empty set: any character
            else:
                if stuff[0] == '!':
                    stuff = '^' + stuff[1:]
                elif stuff[0] in ('^', '['):
                    stuff = '\\' + stuff
                tokens.append(f'[{stuff}]')
        else:
            tokens.append(re.escape(c))

    # Join the fixed pieces, using atomic groups for all non-final stars.
    res = []
    i, n = 0, len(tokens)
    while i < n and tokens[i] is not star:
        res.append(tokens[i])
        i += 1
    while i < n:
        i += 1  # skip the star
        if i == n:
            res.append('.*')
            break
        fixed = []
        while i < n and tokens[i] is not star:
            fixed.append(tokens[i])
            i += 1
        text = ''.join(fixed)
        if i == n:
            res.append('.*')
            res.append(text)
        else:
            res.append(f'(?>.*?{text})')
    return r'(?s:%s)\Z' % ''.join(res)


@functools.lru_cache(maxsize=1024)
def _compile(pat: str):
    return re.compile(_translate(pat)).match


def match(name: str, pat: str) -> bool:
    return _compile(pat)(name) is not None
