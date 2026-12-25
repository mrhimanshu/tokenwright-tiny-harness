"""Parse and format durations for the timer box."""

import math
import re
from fractions import Fraction

__all__ = ["parse_duration", "format_duration"]

_MAX_SECONDS = 30 * 86400

_UNIT_NAMES = {
    604800: ("w", "wk", "wks", "week", "weeks"),
    86400: ("d", "day", "days"),
    3600: ("h", "hr", "hrs", "hour", "hours"),
    60: ("m", "min", "mins", "minute", "minutes"),
    1: ("s", "sec", "secs", "second", "seconds"),
}
_UNITS = {
    name: size for size, names in _UNIT_NAMES.items() for name in names
}

_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_BARE_RE = re.compile(_NUMBER)
_TERM_RE = re.compile(rf"\s*({_NUMBER})\s*([a-z]+)")
# M:SS or H:MM:SS. The first field is unbounded; later fields must be below 60.
_CLOCK_RE = re.compile(r"(?:([0-9]+):([0-5]?[0-9])|([0-9]+)):([0-5]?[0-9])")


def parse_duration(text: str) -> int:
    """Convert user-typed duration text into whole seconds.

    Raises ValueError if the text is empty, negative, unparseable,
    or longer than 30 days.
    """
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("duration is empty")

    if clock := _CLOCK_RE.fullmatch(cleaned):
        hours, minutes, lone_minutes, seconds = clock.groups()
        total = Fraction(
            int(hours or 0) * 3600
            + int(minutes or lone_minutes) * 60
            + int(seconds)
        )
    elif _BARE_RE.fullmatch(cleaned):
        total = Fraction(cleaned) * 60
    else:
        total = _parse_units(cleaned)

    if total > _MAX_SECONDS:
        raise ValueError("duration is longer than 30 days")
    return math.floor(total + Fraction(1, 2))


def _parse_units(text: str) -> Fraction:
    """Sum a sequence of number-and-unit terms such as '1h 30m'."""
    total = Fraction(0)
    position = 0
    while position < len(text):
        term = _TERM_RE.match(text, position)
        if term is None or term[2] not in _UNITS:
            raise ValueError(f"cannot parse duration: {text!r}")
        total += Fraction(term[1]) * _UNITS[term[2]]
        position = term.end()
    return total


def format_duration(seconds: int) -> str:
    """Format whole seconds as text such as '1h 30m' or '2d 5s'."""
    if seconds < 0:
        raise ValueError("duration cannot be negative")

    parts = []
    for suffix, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{suffix}")
    return " ".join(parts) or "0s"
