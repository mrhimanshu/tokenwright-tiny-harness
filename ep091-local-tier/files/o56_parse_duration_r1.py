import re

_DURATION_RE = re.compile(
    r"(?:([0-9]+)d)?(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?"
)
_UNIT_SECONDS = (86400, 3600, 60, 1)


def parse_duration(s: str) -> int:
    """Parse a duration such as "1h30m" into a number of seconds.

    Raises ValueError if the string is not a valid duration.
    """
    if not isinstance(s, str) or not s:
        raise ValueError(f"invalid duration: {s!r}")

    # fullmatch (rather than a "$" anchor) also rejects a trailing newline,
    # and [0-9] (rather than \d) rejects non-ASCII digits.
    match = _DURATION_RE.fullmatch(s)
    if match is None:
        raise ValueError(f"invalid duration: {s!r}")

    return sum(
        int(value) * seconds
        for value, seconds in zip(match.groups(), _UNIT_SECONDS)
        if value is not None
    )
