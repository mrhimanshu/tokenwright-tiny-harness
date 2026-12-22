"""Debian package version comparison, equivalent to `dpkg --compare-versions`."""


def _order(c: str) -> int:
    """Sort weight of a non-digit character, following dpkg's rules."""
    if c.isdigit():
        return 0
    if ("a" <= c <= "z") or ("A" <= c <= "Z"):
        return ord(c)
    if c == "~":
        return -1
    if c:
        return ord(c) + 256
    return 0  # end of string


def _sign(x: int) -> int:
    return (x > 0) - (x < 0)


def _verrevcmp(a: str, b: str) -> int:
    """dpkg's verrevcmp: compare two upstream or revision strings."""
    i = 0
    j = 0
    la, lb = len(a), len(b)
    while i < la or j < lb:
        # Non-digit part.
        while (i < la and not a[i].isdigit()) or (j < lb and not b[j].isdigit()):
            ac = _order(a[i]) if i < la else 0
            bc = _order(b[j]) if j < lb else 0
            if ac != bc:
                return _sign(ac - bc)
            i += 1
            j += 1
        # Digit part: skip leading zeros, then compare numerically.
        while i < la and a[i] == "0":
            i += 1
        while j < lb and b[j] == "0":
            j += 1
        first_diff = 0
        while i < la and j < lb and a[i].isdigit() and b[j].isdigit():
            if first_diff == 0:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1
        if i < la and a[i].isdigit():
            return 1
        if j < lb and b[j].isdigit():
            return -1
        if first_diff:
            return _sign(first_diff)
    return 0


def _parse(v: str):
    """Split a version into (epoch:int, upstream:str, revision:str)."""
    epoch = 0
    rest = v
    colon = v.find(":")
    if colon != -1:
        epoch_str = v[:colon]
        if epoch_str.isdigit():
            epoch = int(epoch_str)
            rest = v[colon + 1:]
    hyphen = rest.rfind("-")
    if hyphen != -1:
        upstream = rest[:hyphen]
        revision = rest[hyphen + 1:]
    else:
        upstream = rest
        revision = ""
    return epoch, upstream, revision


def compare(a: str, b: str) -> int:
    """Return -1, 0 or 1 comparing Debian versions a and b like dpkg."""
    ea, ua, ra = _parse(a)
    eb, ub, rb = _parse(b)
    if ea != eb:
        return -1 if ea < eb else 1
    c = _verrevcmp(ua, ub)
    if c:
        return c
    return _verrevcmp(ra, rb)
