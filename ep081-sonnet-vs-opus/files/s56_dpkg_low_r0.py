"""Debian package version comparison (Debian Policy 5.6.12, as in dpkg)."""

_DIGITS = frozenset("0123456789")


def _order(s: str, i: int) -> int:
    """Sort weight of s[i] within a non-digit part."""
    if i >= len(s) or s[i] in _DIGITS:
        return 0
    c = s[i]
    if c == "~":
        return -1
    if c.isascii() and c.isalpha():
        return ord(c)
    return ord(c) + 256


def _sign(x, y) -> int:
    return (x > y) - (x < y)


def _compare_number(x: str, y: str) -> int:
    """Compare digit strings numerically, with no length limit."""
    x = x.lstrip("0")
    y = y.lstrip("0")
    return _sign((len(x), x), (len(y), y))


def _compare_part(a: str, b: str) -> int:
    """Compare two upstream versions or two Debian revisions."""
    i = j = 0
    while i < len(a) or j < len(b):
        # Non-digit part
        while (i < len(a) and a[i] not in _DIGITS) or (
            j < len(b) and b[j] not in _DIGITS
        ):
            result = _sign(_order(a, i), _order(b, j))
            if result:
                return result
            i += 1
            j += 1

        # Digit part
        start_a, start_b = i, j
        while i < len(a) and a[i] in _DIGITS:
            i += 1
        while j < len(b) and b[j] in _DIGITS:
            j += 1
        result = _compare_number(a[start_a:i], b[start_b:j])
        if result:
            return result
    return 0


def _split(version: str) -> tuple[str, str, str]:
    """Split a version into (epoch, upstream_version, debian_revision)."""
    epoch, colon, rest = version.partition(":")
    if not colon:
        epoch, rest = "0", version
    upstream, hyphen, revision = rest.rpartition("-")
    if not hyphen:
        upstream, revision = rest, ""
    return epoch, upstream, revision


def compare(a: str, b: str) -> int:
    """Return -1, 0 or 1 as version a is lower than, equal to or higher than b."""
    epoch_a, upstream_a, revision_a = _split(a)
    epoch_b, upstream_b, revision_b = _split(b)
    return (
        _compare_number(epoch_a, epoch_b)
        or _compare_part(upstream_a, upstream_b)
        or _compare_part(revision_a, revision_b)
    )
