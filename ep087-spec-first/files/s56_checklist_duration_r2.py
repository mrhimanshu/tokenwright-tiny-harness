"""Parse and format durations for the timer box."""

import math
import re
from fractions import Fraction

_MAX_SECONDS = 30 * 24 * 60 * 60

_UNIT_NAMES = {
    7 * 86400: ("w", "wk", "wks", "week", "weeks"),
    86400: ("d", "day", "days"),
    3600: ("h", "hr", "hrs", "hour", "hours"),
    60: ("m", "min", "mins", "minute", "minutes"),
    1: ("s", "sec", "secs", "second", "seconds"),
}
_UNITS = {name: size for size, names in _UNIT_NAMES.items() for name in names}

_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_BARE_RE = re.compile(_NUMBER)
_PART_RE = re.compile(rf"\s*({_NUMBER})\s*([a-z]+)")
# Either M:SS or H:MM:SS. The leading field is not limited to 59.
_CLOCK_RE = re.compile(r"([0-9]+):([0-5]?[0-9])(?::([0-5]?[0-9]))?")


def parse_duration(text: str) -> int:
    """Convert user-typed duration text into whole seconds.

    Raises ValueError if the text is empty, negative, unparseable,
    or longer than 30 days.
    """
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("duration is empty")

    if _BARE_RE.fullmatch(cleaned):
        total = Fraction(cleaned) * 60
    elif clock := _CLOCK_RE.fullmatch(cleaned):
        total = Fraction(0)
        for field in clock.groups():
            if field is not None:
                total = total * 60 + int(field)
    else:
        total = _parse_units(cleaned)

    if total > _MAX_SECONDS:
        raise ValueError("duration is over 30 days")
    return math.floor(total + Fraction(1, 2))


def _parse_units(text: str) -> Fraction:
    """Sum a sequence of number-and-unit pairs such as '1h 30m'."""
    total = Fraction(0)
    position = 0
    while position < len(text):
        part = _PART_RE.match(text, position)
        if part is None or part[2] not in _UNITS:
            raise ValueError(f"cannot parse duration: {text!r}")
        total += Fraction(part[1]) * _UNITS[part[2]]
        position = part.end()
    return total


def format_duration(seconds: int) -> str:
    """Format whole seconds as text such as '1h 30m' or '2d 5s'.

    Raises ValueError if seconds is negative.
    """
    if seconds < 0:
        raise ValueError("duration cannot be negative")

    parts = []
    remaining = seconds
    for suffix, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        count, remaining = divmod(remaining, size)
        if count:
            parts.append(f"{count}{suffix}")
    return " ".join(parts) or "0s"
