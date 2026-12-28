import re

_UNIT_SECONDS = {"d": 86400, "h": 3600, "m": 60, "s": 1}

# Units must appear in order d, h, m, s, each at most once.
# Digits are restricted to ASCII 0-9 (not Unicode digits).
_DURATION_RE = re.compile(
    r"(?:([0-9]+)d)?"
    r"(?:([0-9]+)h)?"
    r"(?:([0-9]+)m)?"
    r"(?:([0-9]+)s)?"
)


def parse_duration(s: str) -> int:
    """Parse a duration such as "1h30m" into a number of seconds.

    Format: one or more parts, each a non-empty run of ASCII digits followed
    by a unit from d (86400 s), h (3600 s), m (60 s), s (1 s). Units must
    appear in the order d, h, m, s, each at most once. No other characters
    (spaces, signs, etc.) are allowed.

    Raises ValueError for any invalid input, including the empty string.
    """
    if not isinstance(s, str):
        raise ValueError(f"duration must be a string, got {type(s).__name__}")

    match = _DURATION_RE.fullmatch(s)
    if match is None or not s:
        raise ValueError(f"invalid duration: {s!r}")

    units = ("d", "h", "m", "s")
    total = 0
    any_part = False
    for unit, group in zip(units, match.groups()):
        if group is not None:
            any_part = True
            total += int(group) * _UNIT_SECONDS[unit]

    if not any_part:
        raise ValueError(f"invalid duration: {s!r}")

    return total
