"""Parse and format durations for the timer box."""

import re
from fractions import Fraction

__all__ = ["parse_duration", "format_duration"]

_MAX_SECONDS = 30 * 86400

_UNITS = {
    alias: size
    for size, aliases in (
        (604800, ("w", "wk", "wks", "week", "weeks")),
        (86400, ("d", "day", "days")),
        (3600, ("h", "hr", "hrs", "hour", "hours")),
        (60, ("m", "min", "mins", "minute", "minutes")),
        (1, ("s", "sec", "secs", "second", "seconds")),
    )
    for alias in aliases
}

_NUMBER = r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
_BARE = re.compile(_NUMBER)
_CLOCK = re.compile(r"[0-9]+(?::[0-5]?[0-9]){1,2}(?:\.[0-9]+)?")
_COMPONENT = re.compile(rf"\s*({_NUMBER})\s*([a-z]+)\s*")


def parse_duration(text: str) -> int:
    """Return the duration described by text, in whole seconds.

    Raises ValueError if text is empty, negative, unparseable,
    or longer than 30 days.
    """
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("duration is empty")

    total = Fraction(0)
    if _BARE.fullmatch(cleaned):
        total = Fraction(cleaned) * 60
    elif _CLOCK.fullmatch(cleaned):
        for field in cleaned.split(":"):
            total = total * 60 + Fraction(field)
    else:
        position = 0
        while position < len(cleaned):
            match = _COMPONENT.match(cleaned, position)
            if match is None or match[2] not in _UNITS:
                raise ValueError(f"cannot parse duration: {text!r}")
            total += Fraction(match[1]) * _UNITS[match[2]]
            position = match.end()

    if total > _MAX_SECONDS:
        raise ValueError("duration is over 30 days")
    return int(total + Fraction(1, 2))


def format_duration(seconds: int) -> str:
    """Format whole seconds as, for example, '1h 30m' or '2d 5s'."""
    if seconds < 0:
        raise ValueError("duration cannot be negative")

    parts = []
    for suffix, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{suffix}")
    return " ".join(parts) or "0s"
