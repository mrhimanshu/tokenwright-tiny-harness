"""Debian package version comparison, equivalent to `dpkg --compare-versions`."""

_DIGITS = frozenset("0123456789")


def _order(s: str, i: int) -> int:
    """Sort weight of the character at s[i] within a non-digit part."""
    if i >= len(s):
        return 0
    c = s[i]
    if c in _DIGITS:
        return 0
    if c == "~":
        return -1
    if c.isascii() and c.isalpha():
        return ord(c)
    return ord(c) + 256


def _verrevcmp(a: str, b: str) -> int:
    """Compare two upstream versions or two Debian revisions."""
    i = j = 0
    la, lb = len(a), len(b)

    while i < la or j < lb:
        # Non-digit part: compare character by character.
        while (i < la and a[i] not in _DIGITS) or (j < lb and b[j] not in _DIGITS):
            x, y = _order(a, i), _order(b, j)
            if x != y:
                return -1 if x < y else 1
            i += 1
            j += 1

        # Digit part: compare numerically, without integer conversion.
        while i < la and a[i] == "0":
            i += 1
        while j < lb and b[j] == "0":
            j += 1

        first_diff = 0
        while i < la and j < lb and a[i] in _DIGITS and b[j] in _DIGITS:
            if not first_diff:
                first_diff = ord(a[i]) - ord(b[j])
            i += 1
            j += 1

        # The longer run of digits is the larger number.
        if i < la and a[i] in _DIGITS:
            return 1
        if j < lb and b[j] in _DIGITS:
            return -1
        if first_diff:
            return -1 if first_diff < 0 else 1

    return 0


def _parse(version: str) -> tuple[int, str, str]:
    """Split a version into (epoch, upstream_version, debian_revision)."""
    version = version.strip()

    epoch = 0
    head, colon, tail = version.partition(":")
    if colon:
        epoch = int(head)
        version = tail

    upstream, hyphen, revision = version.rpartition("-")
    if not hyphen:
        upstream, revision = version, ""

    return epoch, upstream, revision


def compare(a: str, b: str) -> int:
    """Return -1, 0 or 1 as version a is earlier than, equal to or later than b."""
    epoch_a, upstream_a, revision_a = _parse(a)
    epoch_b, upstream_b, revision_b = _parse(b)

    if epoch_a != epoch_b:
        return -1 if epoch_a < epoch_b else 1

    return _verrevcmp(upstream_a, upstream_b) or _verrevcmp(revision_a, revision_b)
