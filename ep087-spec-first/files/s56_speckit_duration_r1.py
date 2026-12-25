"""Parse and format durations for the timer box."""

import math
import re
from fractions import Fraction

__all__ = ["parse_duration", "format_duration"]

MAX_SECONDS = 30 * 86400

_UNIT_NAMES = {
    "w": ("w", "wk", "wks", "week", "weeks"),
    "d": ("d", "day", "days"),
    "h": ("h", "hr", "hrs", "hour", "hours"),
    "m": ("m", "min", "mins", "minute", "minutes"),
    "s": ("s", "sec", "secs", "second", "seconds"),
}
_UNIT_SECONDS = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}
_UNITS = {name: unit for unit, names in _UNIT_NAMES.items() for name in names}

_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_BARE_PATTERN = re.compile(_NUMBER)
_CLOCK_PATTERN = re.compile(r"[0-9]+(?::[0-9]{1,2}){1,2}")
_PAIR_PATTERN = re.compile(
    rf"\s*({_NUMBER})\s*([a-z]+)", re.ASCII | re.IGNORECASE
)


def parse_duration(text: str) -> int:
    """Return the number of whole seconds described by text.

    Accepts number-and-unit pairs ("1h 30m", "1.5 hours"), clock style
    ("1:30" is m:ss, "1:02:03" is h:mm:ss) or a bare number of minutes.
    Halves round up.

    Raises:
        ValueError: if text is empty, negative, unparseable or over 30 days.
    """
    stripped = text.strip()
    if not stripped:
        raise ValueError("duration is empty")

    if _BARE_PATTERN.fullmatch(stripped):
        total = Fraction(stripped) * 60
    elif _CLOCK_PATTERN.fullmatch(stripped):
        total = _parse_clock(stripped)
    else:
        total = _parse_pairs(stripped)

    # The limit applies to the exact total, before rounding.
    if total > MAX_SECONDS:
        raise ValueError("duration is over 30 days")

    return math.floor(total + Fraction(1, 2))


def _parse_clock(text: str) -> Fraction:
    """Return the seconds in an already matched clock string."""
    first, *rest = (int(field) for field in text.split(":"))
    total = first
    for field in rest:
        if field > 59:
            raise ValueError(f"clock field out of range in {text!r}")
        total = total * 60 + field
    return Fraction(total)


def _parse_pairs(text: str) -> Fraction:
    """Return the exact seconds in a string of number-and-unit pairs."""
    total = Fraction(0)
    seen = set()
    position = 0
    while position < len(text):
        match = _PAIR_PATTERN.match(text, position)
        if match is None:
            raise ValueError(f"cannot parse duration {text!r}")

        number, name = match.groups()
        unit = _UNITS.get(name.lower())
        if unit is None:
            raise ValueError(f"unknown unit {name!r}")
        if unit in seen:
            raise ValueError(f"unit {unit!r} appears more than once")

        seen.add(unit)
        total += Fraction(number) * _UNIT_SECONDS[unit]
        position = match.end()
    return total


def format_duration(seconds: int) -> str:
    """Return seconds as text such as "1d 2h 3m 4s", omitting zero units.

    Raises:
        ValueError: if seconds is negative.
    """
    if seconds < 0:
        raise ValueError("seconds must not be negative")

    parts = []
    remaining = seconds
    for unit in ("d", "h", "m", "s"):
        value, remaining = divmod(remaining, _UNIT_SECONDS[unit])
        if value:
            parts.append(f"{value}{unit}")
    return " ".join(parts) or "0s"
