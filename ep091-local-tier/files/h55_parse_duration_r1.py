import re

_UNITS = (86400, 3600, 60, 1)  # d, h, m, s

# Each part is optional in the pattern; the code below requires at least one part.
# [0-9] is used instead of \d so that non-ASCII digits are rejected.
_PATTERN = re.compile(
    r"(?:([0-9]+)d)?"
    r"(?:([0-9]+)h)?"
    r"(?:([0-9]+)m)?"
    r"(?:([0-9]+)s)?"
)


def parse_duration(s: str) -> int:
    """Parse a duration such as "1h30m" into a number of seconds.

    Format: one or more parts, each a non-empty run of decimal digits followed
    by a unit (d, h, m, s). Units must appear in the order d, h, m, s, each at
    most once. Anything else (including the empty string) raises ValueError.
    """
    if not isinstance(s, str):
        raise ValueError(f"duration must be a string, got {type(s).__name__}")

    match = _PATTERN.fullmatch(s)
    if match is None:
        raise ValueError(f"invalid duration: {s!r}")

    groups = match.groups()
    if all(g is None for g in groups):
        # Covers the empty string, which matches the all-optional pattern.
        raise ValueError(f"invalid duration: {s!r}")

    total = 0
    for digits, multiplier in zip(groups, _UNITS):
        if digits is not None:
            total += int(digits) * multiplier
    return total
