"""Parse and format durations for the timer box."""

import math
import re
from fractions import Fraction

_MAX_SECONDS = 30 * 86400

# (seconds per unit, accepted spellings)
_UNIT_GROUPS = (
    (604800, ("w", "wk", "wks", "week", "weeks")),
    (86400, ("d", "day", "days")),
    (3600, ("h", "hr", "hrs", "hour", "hours")),
    (60, ("m", "min", "mins", "minute", "minutes")),
    (1, ("s", "sec", "secs", "second", "seconds")),
)
_UNITS = {name: size for size, names in _UNIT_GROUPS for name in names}

_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_BARE_PATTERN = re.compile(_NUMBER)
_PAIR_PATTERN = re.compile(rf"\s*({_NUMBER})\s*([a-z]+)")
_CLOCK_PATTERN = re.compile(r"([0-9]+):([0-5][0-9])(?::([0-5][0-9]))?")


def parse_duration(text: str) -> int:
    """Turn timer box input into whole seconds, rounding halves up.

    Accepts unit pairs ("1h 30m", "2 hours"), clock style ("1:30" or
    "1:02:03") and a bare number, which means minutes.

    Raises ValueError for empty, negative or unparseable input, and for
    totals over 30 days.
    """
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("duration is empty")

    clock = _CLOCK_PATTERN.fullmatch(cleaned)
    if clock:
        total = Fraction(0)
        for field in clock.groups():
            if field is not None:
                total = total * 60 + int(field)
    elif _BARE_PATTERN.fullmatch(cleaned):
        total = Fraction(cleaned) * 60
    else:
        total = _sum_pairs(cleaned)

    # Check the exact total, so rounding cannot bring it under the limit.
    if total > _MAX_SECONDS:
        raise ValueError("duration is over 30 days")

    return math.floor(total + Fraction(1, 2))


def _sum_pairs(text: str) -> Fraction:
    """Return the exact seconds in a string of number and unit pairs."""
    total = Fraction(0)
    seen = set()
    position = 0

    while position < len(text):
        pair = _PAIR_PATTERN.match(text, position)
        if not pair:
            raise ValueError("duration could not be parsed")

        number, unit = pair.groups()
        size = _UNITS.get(unit)
        if size is None:
            raise ValueError(f"unknown duration unit: {unit!r}")
        if size in seen:
            raise ValueError(f"repeated duration unit: {unit!r}")

        seen.add(size)
        total += Fraction(number) * size
        position = pair.end()

    return total


def format_duration(seconds: int) -> str:
    """Format whole seconds as text such as "1h 30m", "2d 5s" or "0s".

    Raises ValueError if seconds is negative.
    """
    if seconds < 0:
        raise ValueError("duration cannot be negative")

    parts = []
    remaining = seconds
    for suffix, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        value, remaining = divmod(remaining, size)
        if value:
            parts.append(f"{value}{suffix}")

    return " ".join(parts) or "0s"
