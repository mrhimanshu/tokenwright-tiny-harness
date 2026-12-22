_DIGITS = "0123456789"


def _order(s: str, i: int) -> int:
    if i >= len(s):
        return 0
    c = s[i]
    if c in _DIGITS:
        return 0
    if c == "~":
        return -1
    if ("a" <= c <= "z") or ("A" <= c <= "Z"):
        return ord(c)
    return ord(c) + 256


def _cmp_digits(x: str, y: str) -> int:
    x = x.lstrip("0")
    y = y.lstrip("0")
    kx = (len(x), x)
    ky = (len(y), y)
    return (kx > ky) - (kx < ky)


def _verrevcmp(a: str, b: str) -> int:
    i = j = 0
    la, lb = len(a), len(b)
    while i < la or j < lb:
        # Non-digit part
        while (i < la and a[i] not in _DIGITS) or (
            j < lb and b[j] not in _DIGITS
        ):
            oa = _order(a, i)
            ob = _order(b, j)
            if oa != ob:
                return -1 if oa < ob else 1
            i += 1
            j += 1
        # Digit part
        si, sj = i, j
        while i < la and a[i] in _DIGITS:
            i += 1
        while j < lb and b[j] in _DIGITS:
            j += 1
        r = _cmp_digits(a[si:i], b[sj:j])
        if r:
            return r
    return 0


def _parse(v: str) -> tuple[str, str, str]:
    v = v.strip()
    epoch, sep, rest = v.partition(":")
    if not sep:
        epoch, rest = "0", v
    upstream, sep, revision = rest.rpartition("-")
    if not sep:
        upstream, revision = rest, ""
    return epoch, upstream, revision


def compare(a: str, b: str) -> int:
    """Compare two Debian version strings; return -1, 0 or 1."""
    ea, ua, ra = _parse(a)
    eb, ub, rb = _parse(b)
    return _cmp_digits(ea, eb) or _verrevcmp(ua, ub) or _verrevcmp(ra, rb)
