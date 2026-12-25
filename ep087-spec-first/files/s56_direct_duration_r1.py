"""Parse and format durations for the timer box."""

import math
import re
from fractions import Fraction

__all__ = ["parse_duration", "format_duration"]

_MAX_SECONDS = 30 * 24 * 60 * 60

_UNIT_NAMES = {
    7 * 86400: ("w", "wk", "wks", "week", "weeks"),
    86400: ("d", "day", "days"),
    3600: ("h", "hr", "hrs", "hour", "hours"),
    60: ("m", "min", "mins", "minute", "minutes"),
    1: ("s", "sec", "secs", "second", "seconds"),
}
_UNITS = {name: size for size, names in _UNIT_NAMES.items() for name in names}

_NUMBER = r"(?:\d+(?:\.\d+)?|\.\d+)"
_BARE_RE = re.compile(_NUMBER, re.ASCII)
_PART_RE = re.compile(rf"({_NUMBER})\s*([a-z]+)\s*", re.ASCII)
# M:SS or H:MM:SS. The first field may be any size; later fields are 0-59.
_CLOCK_RE = re.compile(r"(\d+):([0-5]?\d)(?::([0-5]?\d))?", re.ASCII)


def parse_duration(text: str) -> int:
    """Convert user input to whole seconds (halves round up).

    Raises ValueError for empty, negative or unparseable input,
    and for totals over 30 days.
    """
    cleaned = text.strip().lower()
    error = ValueError(f"invalid duration: {text!r}")

    if clock := _CLOCK_RE.fullmatch(cleaned):
        total = Fraction(0)
        for field in clock.groups():
            if field is not None:
                total = total * 60 + int(field)
    elif _BARE_RE.fullmatch(cleaned):
        total = Fraction(cleaned) * 60
    else:
        total = Fraction(0)
        position = 0
        while position < len(cleaned):
            part = _PART_RE.match(cleaned, position)
            if part is None or part[2] not in _UNITS:
                raise error
            total += Fraction(part[1]) * _UNITS[part[2]]
            position = part.end()
        if position == 0:
            raise error

    if total > _MAX_SECONDS:
        raise ValueError(f"duration is over 30 days: {text!r}")
    return math.floor(total + Fraction(1, 2))


def format_duration(seconds: int) -> str:
    """Format whole seconds like '1h 30m', using days as the largest unit."""
    if seconds < 0:
        raise ValueError("duration cannot be negative")

    parts = []
    for suffix, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{suffix}")
    return " ".join(parts) or "0s"
