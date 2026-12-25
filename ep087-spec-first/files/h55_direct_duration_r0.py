"""Parse user-entered timer durations and format seconds for display."""

import math
import re
from fractions import Fraction

__all__ = ["parse_duration", "format_duration"]

MAX_SECONDS = 30 * 24 * 60 * 60  # 30 days

_UNIT_SECONDS = {
    "w": 7 * 86400, "wk": 7 * 86400, "wks": 7 * 86400,
    "week": 7 * 86400, "weeks": 7 * 86400,
    "d": 86400, "day": 86400, "days": 86400,
    "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
    "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
    "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,
}

_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_NUMBER_RE = re.compile(_NUMBER)
_TOKEN_RE = re.compile(r"\s*(" + _NUMBER + r")\s*([a-z]+)\s*")
_BARE_RE = re.compile(_NUMBER)
_CLOCK_RE = re.compile(r"([0-9]+):([0-9]+)(?::([0-9]+))?")


def _round_half_up(value: Fraction) -> int:
    return math.floor(value + Fraction(1, 2))


def _finish(total: Fraction) -> int:
    seconds = _round_half_up(total)
    if seconds < 0:
        raise ValueError("negative durations are not allowed")
    if seconds > MAX_SECONDS:
        raise ValueError("duration exceeds 30 days")
    return seconds


def parse_duration(text: str) -> int:
    """Convert user input such as '1h30m', '1:02:03', or '45' into whole seconds.

    Raises ValueError for empty, negative, unparseable, or over-30-day input.
    """
    if not isinstance(text, str):
        raise ValueError("duration must be a string")

    s = text.strip().lower()
    if not s:
        raise ValueError("empty duration")

    # Clock style: M:SS or H:MM:SS
    clock = _CLOCK_RE.fullmatch(s)
    if clock:
        if clock.group(3) is None:
            minutes, secs = int(clock.group(1)), int(clock.group(2))
            if secs >= 60:
                raise ValueError("seconds field must be less than 60")
            total = Fraction(minutes * 60 + secs)
        else:
            hours = int(clock.group(1))
            minutes, secs = int(clock.group(2)), int(clock.group(3))
            if minutes >= 60 or secs >= 60:
                raise ValueError("minutes and seconds fields must be less than 60")
            total = Fraction(hours * 3600 + minutes * 60 + secs)
        return _finish(total)

    # Bare number: minutes
    if _BARE_RE.fullmatch(s):
        return _finish(Fraction(s) * 60)

    # Sequence of number+unit groups
    total = Fraction(0)
    pos = 0
    while pos < len(s):
        m = _TOKEN_RE.match(s, pos)
        if not m:
            raise ValueError(f"cannot parse duration: {text!r}")
        number, unit = m.group(1), m.group(2)
        if unit not in _UNIT_SECONDS:
            raise ValueError(f"unknown unit {unit!r} in {text!r}")
        total += Fraction(number) * _UNIT_SECONDS[unit]
        pos = m.end()

    if pos == 0:
        raise ValueError(f"cannot parse duration: {text!r}")
    return _finish(total)


def format_duration(seconds: int) -> str:
    """Format whole seconds as e.g. '1h 30m', '2d 5s', '8d', or '0s'."""
    n = int(seconds)
    if n < 0:
        raise ValueError("cannot format a negative duration")

    parts = []
    for unit, size in (("d", 86400), ("h", 3600), ("m", 60), ("s", 1)):
        quotient, n = divmod(n, size)
        if quotient:
            parts.append(f"{quotient}{unit}")
    return " ".join(parts) if parts else "0s"
