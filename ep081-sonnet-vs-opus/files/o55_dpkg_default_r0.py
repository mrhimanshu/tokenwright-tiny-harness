"""Compare Debian package version strings like `dpkg --compare-versions`."""


def _order(c: str) -> int:
    # Weight of one character in a non-digit part ("" means end of string).
    if c == "":
        return 0
    if "0" <= c <= "9":
        return 0
    if ("a" <= c <= "z") or ("A" <= c <= "Z"):
        return ord(c)
    if c == "~":
        return -1
    return ord(c) + 256


def _isdigit(c: str) -> bool:
    return c != "" and "0" <= c <= "9"


def _verrevcmp(a: str, b: str) -> int:
    i = j = 0
    la, lb = len(a), len(b)

    def ch(s, k, n):
        return s[k] if k < n else ""

    while i < la or j < lb:
        first_diff = 0
        # Non-digit part.
        while (i < la and not _isdigit(a[i])) or (j < lb and not _isdigit(b[j])):
            ac = _order(ch(a, i, la))
            bc = _order(ch(b, j, lb))
            if ac != bc:
                return ac - bc
            i += 1
            j += 1
        # Digit part: skip leading zeros.
        while i < la and a[i] == "0":
            i += 1
        while j < lb and b[j] == "0":
            j += 1
        while i < la and j < lb and _isdigit(a[i]) and _isdigit(b[j]):
            if not first_diff:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1
        if _isdigit(ch(a, i, la)):
            return 1
        if _isdigit(ch(b, j, lb)):
            return -1
        if first_diff:
            return first_diff
    return 0


def _parse(v: str):
    v = v.strip()
    epoch = 0
    colon = v.find(":")
    if colon != -1:
        ep = v[:colon]
        epoch = int(ep) if ep else 0
        v = v[colon + 1:]
    hyphen = v.rfind("-")
    if hyphen != -1:
        upstream = v[:hyphen]
        revision = v[hyphen + 1:]
    else:
        upstream = v
        revision = ""
    return epoch, upstream, revision


def _sign(x: int) -> int:
    return (x > 0) - (x < 0)


def compare(a: str, b: str) -> int:
    ea, ua, ra = _parse(a)
    eb, ub, rb = _parse(b)
    if ea != eb:
        return 1 if ea > eb else -1
    r = _verrevcmp(ua, ub)
    if r:
        return _sign(r)
    return _sign(_verrevcmp(ra, rb))
