"""Parse and format durations for the timer box.

parse_duration accepts three input styles:
  * a bare number, read as minutes: "45", "1.5"
  * clock style, m:ss or h:mm:ss: "1:30", "1:02:03"
  * number and unit pairs: "1h30m", "2 hours 5 minutes"
"""

import math
import re
from fractions import Fraction

__all__ = ["parse_duration", "format_duration"]

_UNIT_SECONDS = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}

_UNIT_ALIASES = {
    alias: unit
    for unit, aliases in {
        "w": ("w", "wk", "wks", "week", "weeks"),
        "d": ("d", "day", "days"),
        "h": ("h", "hr", "hrs", "hour", "hours"),
        "m": ("m", "min", "mins", "minute", "minutes"),
        "s": ("s", "sec", "secs", "second", "seconds"),
    }.items()
    for alias in aliases
}

_MAX_SECONDS = 30 * _UNIT_SECONDS["d"]

_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_BARE_PATTERN = re.compile(_NUMBER)
_CLOCK_PATTERN = re.compile(r"([0-9]+):([0-9]{1,2})(?::([0-9]{1,2}))?")
_PAIR_PATTERN = re.compile(rf"({_NUMBER})\s*([A-Za-z]+)\s*")


def parse_duration(text: str) -> int:
    """Return the duration described by text as whole seconds.

    Halves round up. Raise ValueError if the text is empty, negative,
    unparseable, or describes more than 30 days.
    """
    stripped = text.strip()
    if not stripped:
        raise ValueError("duration is empty")

    if _BARE_PATTERN.fullmatch(stripped):
        total = Fraction(stripped) * _UNIT_SECONDS["m"]
    elif match := _CLOCK_PATTERN.fullmatch(stripped):
        total = _clock_seconds(match)
    else:
        total = _unit_seconds(stripped)

    # The limit applies to the exact total, before rounding.
    if total > _MAX_SECONDS:
        raise ValueError("duration is longer than 30 days")

    return math.floor(total + Fraction(1, 2))


def _clock_seconds(match: re.Match[str]) -> Fraction:
    """Return the seconds for a matched m:ss or h:mm:ss string."""
    first, *rest = (int(part) for part in match.groups() if part is not None)
    total = first
    for part in rest:
        if part > 59:
            raise ValueError("clock minutes and seconds must be below 60")
        total = total * 60 + part
    return Fraction(total)


def _unit_seconds(text: str) -> Fraction:
    """Return the seconds for a string of number and unit pairs."""
    total = Fraction(0)
    seen = set()
    position = 0

    while position < len(text):
        match = _PAIR_PATTERN.match(text, position)
        if match is None:
            raise ValueError(f"cannot parse duration: {text!r}")

        number, word = match.groups()
        unit = _UNIT_ALIASES.get(word.lower())
        if unit is None:
            raise ValueError(f"unknown duration unit: {word!r}")
        if unit in seen:
            raise ValueError(f"repeated duration unit: {word!r}")

        seen.add(unit)
        total += Fraction(number) * _UNIT_SECONDS[unit]
        position = match.end()

    return total


def format_duration(seconds: int) -> str:
    """Return seconds as text such as "1h 30m", using d, h, m and s.

    Raise ValueError if seconds is negative.
    """
    if seconds < 0:
        raise ValueError("seconds must not be negative")

    parts = []
    remaining = seconds
    for unit in ("d", "h", "m", "s"):
        count, remaining = divmod(remaining, _UNIT_SECONDS[unit])
        if count:
            parts.append(f"{count}{unit}")

    return " ".join(parts) or "0s"
