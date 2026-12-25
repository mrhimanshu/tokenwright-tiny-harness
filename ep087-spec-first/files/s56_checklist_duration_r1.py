"""Parse and format timer durations."""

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

_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_BARE = re.compile(_NUMBER)
_TERM = re.compile(rf"\s*({_NUMBER})\s*([a-z]+)")
_CLOCK = re.compile(r"([0-9]+)(?::([0-9]{1,2}))?:([0-9]{1,2})")


def _parse_clock(text: str) -> int:
    match = _CLOCK.fullmatch(text)
    if match is None:
        raise ValueError(f"invalid clock duration: {text!r}")

    fields = [int(field) for field in match.groups() if field is not None]
    if any(field >= 60 for field in fields[1:]):
        raise ValueError(f"clock field out of range: {text!r}")

    total = 0
    for field in fields:
        total = total * 60 + field
    return total


def _parse_terms(text: str) -> Fraction:
    total = Fraction(0)
    position = 0
    while position < len(text):
        match = _TERM.match(text, position)
        if match is None:
            raise ValueError(f"invalid duration: {text!r}")

        number, unit = match.groups()
        if unit not in _UNITS:
            raise ValueError(f"unknown unit: {unit!r}")

        total += Fraction(number) * _UNITS[unit]
        position = match.end()
    return total


def parse_duration(text: str) -> int:
    """Convert timer box input to whole seconds.

    A bare number means minutes. Raises ValueError for empty, negative,
    or unparseable input, and for durations over 30 days.
    """
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("empty duration")

    if ":" in cleaned:
        total = _parse_clock(cleaned)
    elif _BARE.fullmatch(cleaned):
        total = Fraction(cleaned) * 60
    else:
        total = _parse_terms(cleaned)

    if total > _MAX_SECONDS:
        raise ValueError("duration exceeds 30 days")

    return math.floor(total + Fraction(1, 2))


def format_duration(seconds: int) -> str:
    """Format whole seconds as days, hours, minutes, and seconds."""
    if seconds < 0:
        raise ValueError("duration cannot be negative")

    parts = []
    remaining = seconds
    for suffix, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        count, remaining = divmod(remaining, size)
        if count:
            parts.append(f"{count}{suffix}")

    return " ".join(parts) or "0s"
