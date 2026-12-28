from typing import List, Optional, Tuple

_STAR = 0
_ANY = 1
_LITERAL = 2
_SET = 3

# (kind, literal character, negated, inclusive ranges)
_Token = Tuple[int, str, bool, List[Tuple[str, str]]]


def _parse_ranges(body: str) -> List[Tuple[str, str]]:
    ranges: List[Tuple[str, str]] = []
    i = 0
    n = len(body)
    while i < n:
        if i + 2 < n and body[i + 1] == "-":
            ranges.append((body[i], body[i + 2]))
            i += 3
        else:
            ranges.append((body[i], body[i]))
            i += 1
    return ranges


def _tokenize(pattern: str) -> List[_Token]:
    tokens: List[_Token] = []
    i = 0
    n = len(pattern)
    no_more_sets = False  # avoids repeated failed searches for "]"
    while i < n:
        c = pattern[i]
        if c == "*":
            if not tokens or tokens[-1][0] != _STAR:
                tokens.append((_STAR, "", False, []))
            i += 1
            continue
        if c == "?":
            tokens.append((_ANY, "", False, []))
            i += 1
            continue
        if c == "[" and not no_more_sets:
            start = i + 1
            negated = start < n and pattern[start] == "!"
            if negated:
                start += 1
            # Searching from start + 1 makes a first "]" a literal member.
            end = pattern.find("]", start + 1)
            if end != -1:
                ranges = _parse_ranges(pattern[start:end])
                tokens.append((_SET, "", negated, ranges))
                i = end + 1
                continue
            # A later "[" searches from further right, so it fails too.
            no_more_sets = True
        tokens.append((_LITERAL, c, False, []))
        i += 1
    return tokens


def _matches_one(token: _Token, ch: str) -> bool:
    kind, literal, negated, ranges = token
    if kind == _ANY:
        return True
    if kind == _LITERAL:
        return ch == literal
    if kind == _SET:
        return any(lo <= ch <= hi for lo, hi in ranges) != negated
    return False


def glob_match(pattern: str, name: str) -> bool:
    """Return True if name matches the whole glob pattern."""
    tokens = _tokenize(pattern)
    t = 0
    s = 0
    star: Optional[int] = None
    star_s = 0

    while s < len(name):
        if t < len(tokens) and tokens[t][0] == _STAR:
            star = t
            star_s = s
            t += 1
        elif t < len(tokens) and _matches_one(tokens[t], name[s]):
            t += 1
            s += 1
        elif star is not None:
            # Let the most recent star absorb one more character.
            star_s += 1
            s = star_s
            t = star + 1
        else:
            return False

    while t < len(tokens) and tokens[t][0] == _STAR:
        t += 1
    return t == len(tokens)
