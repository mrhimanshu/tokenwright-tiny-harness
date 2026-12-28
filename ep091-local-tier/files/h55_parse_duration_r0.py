import re

_DURATION_RE = re.compile(
    r"(?:([0-9]+)d)?"
    r"(?:([0-9]+)h)?"
    r"(?:([0-9]+)m)?"
    r"(?:([0-9]+)s)?"
)

_UNIT_SECONDS = (86400, 3600, 60, 1)


def parse_duration(s: str) -> int:
    """Parse a duration such as "1h30m" into a number of seconds.

    Format: one or more parts, each a non-empty run of decimal digits followed
    by a unit (d=86400, h=3600, m=60, s=1). Units must appear in the order
    d, h, m, s, each at most once. Anything else raises ValueError.
    """
    if not isinstance(s, str):
        raise ValueError(f"duration must be a string, got {type(s).__name__}")
    if not s:
        raise ValueError("empty duration string")

    match = _DURATION_RE.fullmatch(s)
    if match is None:
        raise ValueError(f"invalid duration: {s!r}")

    groups = match.groups()
    if all(g is None for g in groups):
        raise ValueError(f"invalid duration: {s!r}")

    total = 0
    for value, unit_seconds in zip(groups, _UNIT_SECONDS):
        if value is not None:
            total += int(value) * unit_seconds
    return total
