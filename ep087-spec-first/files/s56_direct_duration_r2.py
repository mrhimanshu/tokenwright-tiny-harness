"""Parse and format durations typed into a timer box."""

import re
from fractions import Fraction
from math import floor

_MAX_SECONDS = 30 * 24 * 60 * 60

_UNIT_NAMES = {
    7 * 24 * 60 * 60: ("w", "wk", "wks", "week", "weeks"),
    24 * 60 * 60: ("d", "day", "days"),
    60 * 60: ("h", "hr", "hrs", "hour", "hours"),
    60: ("m", "min", "mins", "minute", "minutes"),
    1: ("s", "sec", "secs", "second", "seconds"),
}
_UNITS = {name: size for size, names in _UNIT_NAMES.items() for name in names}

_NUMBER = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
_BARE = re.compile(_NUMBER)
# m:ss or h:mm:ss. Only the first field may exceed 59.
_CLOCK = re.compile(
    r"(?:([0-9]+):([0-5]?[0-9])|([0-9]+))"
    r":([0-5]?[0-9](?:\.[0-9]+)?)"
)
_PART = re.compile(rf"\s*({_NUMBER})\s*([a-z]+)")
_PARTS = re.compile(rf"(?:{_PART.pattern})+")


def _exact_seconds(text: str) -> Fraction:
    """Return the unrounded number of seconds described by cleaned-up text."""
    if _BARE.fullmatch(text):
        return Fraction(text) * 60

    if clock := _CLOCK.fullmatch(text):
        hours, minutes_after_hours, minutes, seconds = clock.groups()
        return (
            int(hours or 0) * 3600
            + int(minutes_after_hours or minutes) * 60
            + Fraction(seconds)
        )

    if _PARTS.fullmatch(text):
        total = Fraction(0)
        for number, unit in _PART.findall(text):
            if unit not in _UNITS:
                raise ValueError(f"unknown time unit: {unit!r}")
            total += Fraction(number) * _UNITS[unit]
        return total

    raise ValueError(f"cannot parse duration: {text!r}")


def parse_duration(text: str) -> int:
    """Convert user input to whole seconds, rounding halves up.

    Raises ValueError for empty, negative or unparseable input, and for
    durations longer than 30 days.
    """
    total = _exact_seconds(text.strip().lower())
    if total > _MAX_SECONDS:
        raise ValueError("duration is longer than 30 days")
    return floor(total + Fraction(1, 2))


def format_duration(seconds: int) -> str:
    """Format whole seconds as, for example, '1h 30m' or '2d 5s'."""
    if seconds < 0:
        raise ValueError("duration cannot be negative")

    parts = []
    for label, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{label}")
    return " ".join(parts) or "0s"
