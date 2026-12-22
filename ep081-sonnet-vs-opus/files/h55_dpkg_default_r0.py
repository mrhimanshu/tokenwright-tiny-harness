"""Debian package version comparison compatible with `dpkg --compare-versions`."""


def _is_digit(c: str) -> bool:
    return "0" <= c <= "9" and c != ""


def _is_alpha(c: str) -> bool:
    return ("a" <= c <= "z") or ("A" <= c <= "Z")


def _order(c: str) -> int:
    """Sort weight of a character as used by dpkg's verrevcmp."""
    if c == "":
        return 0
    if _is_digit(c):
        return 0
    if _is_alpha(c):
        return ord(c)
    if c == "~":
        return -1
    return ord(c) + 256


def _verrevcmp(a: str, b: str) -> int:
    """Port of dpkg's verrevcmp: returns a negative, zero or positive int."""
    i = 0
    j = 0
    la = len(a)
    lb = len(b)

    def ch(s: str, k: int, n: int) -> str:
        return s[k] if k < n else ""

    while i < la or j < lb:
        first_diff = 0

        # Non-digit parts.
        while (i < la and not _is_digit(a[i])) or (j < lb and not _is_digit(b[j])):
            ac = _order(ch(a, i, la))
            bc = _order(ch(b, j, lb))
            if ac != bc:
                return ac - bc
            i += 1
            j += 1

        # Skip leading zeros.
        while i < la and a[i] == "0":
            i += 1
        while j < lb and b[j] == "0":
            j += 1

        # Digit parts, compared numerically (by length then lexically,
        # realised here via first difference after zero-stripping).
        while i < la and j < lb and _is_digit(a[i]) and _is_digit(b[j]):
            if not first_diff:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1

        if i < la and _is_digit(a[i]):
            return 1
        if j < lb and _is_digit(b[j]):
            return -1
        if first_diff:
            return first_diff

    return 0


def _split(version: str):
    """Return (epoch:int, upstream:str, revision:str)."""
    if ":" in version:
        epoch_str, rest = version.split(":", 1)
        epoch = int(epoch_str) if epoch_str else 0
    else:
        epoch = 0
        rest = version

    if "-" in rest:
        upstream, revision = rest.rsplit("-", 1)
    else:
        upstream, revision = rest, ""

    return epoch, upstream, revision


def compare(a: str, b: str) -> int:
    """Compare two Debian version strings like `dpkg --compare-versions`.

    Returns -1 if a < b, 0 if a == b, 1 if a > b.
    """
    ea, ua, ra = _split(a)
    eb, ub, rb = _split(b)

    if ea != eb:
        return -1 if ea < eb else 1

    r = _verrevcmp(ua, ub)
    if r == 0:
        r = _verrevcmp(ra, rb)

    if r < 0:
        return -1
    if r > 0:
        return 1
    return 0
