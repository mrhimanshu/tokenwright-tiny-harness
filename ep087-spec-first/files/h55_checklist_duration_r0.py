import math
import operator
import re
from fractions import Fraction

MAX_SECONDS = 30 * 86400  # 30 days

# Unit word -> seconds per unit. Bare numbers (no unit) are handled separately as minutes.
_UNITS = {
    "w": 604800, "wk": 604800, "wks": 604800, "week": 604800, "weeks": 604800,
    "d": 86400, "day": 86400, "days": 86400,
    "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
    "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
    "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,
}

# One "number [unit]" component. Number: digits with optional fraction, or ".5".
_COMPONENT = re.compile(r"\s*([0-9]+(?:\.[0-9]+)?|\.[0-9]+)\s*([a-z]*)")
_CLOCK_FIRST = re.compile(r"[0-9]+")      # hours (H:MM:SS) or minutes (M:SS); unbounded
_CLOCK_FIELD = re.compile(r"[0-9]{1,2}")  # minutes/seconds fields in H:MM:SS, and seconds


def _parse_components(s: str) -> Fraction:
    total = Fraction(0)
    pos = 0
    while pos < len(s):
        match = _COMPONENT.match(s, pos)
        if match is None:
            raise ValueError(f"unparseable duration: {s!r}")
        number, unit = match.group(1), match.group(2)
        if unit == "":
            multiplier = 60  # bare number means minutes
        elif unit in _UNITS:
            multiplier = _UNITS[unit]
        else:
            raise ValueError(f"unknown unit {unit!r} in duration: {s!r}")
        total += Fraction(number) * multiplier
        pos = match.end()
    return total


def _parse_clock(s: str) -> int:
    parts = s.split(":")
    if len(parts) == 2:
        first, minutes_or_hours_text, seconds_text = None, parts[0], parts[1]
        if not _CLOCK_FIRST.fullmatch(parts[0]) or not _CLOCK_FIELD.fullmatch(parts[1]):
            raise ValueError(f"unparseable clock duration: {s!r}")
        minutes, seconds = int(parts[0]), int(parts[1])
        hours = 0
    elif len(parts) == 3:
        if (not _CLOCK_FIRST.fullmatch(parts[0])
                or not _CLOCK_FIELD.fullmatch(parts[1])
                or not _CLOCK_FIELD.fullmatch(parts[2])):
            raise ValueError(f"unparseable clock duration: {s!r}")
        hours, minutes, seconds = int(parts[0]), int(parts[1]), int(parts[2])
        if minutes >= 60:
            raise ValueError(f"minutes out of range in clock duration: {s!r}")
    else:
        raise ValueError(f"unparseable clock duration: {s!r}")
    if seconds >= 60:
        raise ValueError(f"seconds out of range in clock duration: {s!r}")
    return hours * 3600 + minutes * 60 + seconds


def parse_duration(text: str) -> int:
    """Convert user-typed duration text into whole seconds.

    Accepts unit components ("1h 30m", "2 hours 5 minutes", "1.5h"),
    clock forms ("1:30" = M:SS, "1:02:03" = H:MM:SS), and bare numbers
    (treated as minutes). The result is rounded to the nearest second,
    halves rounding up. Raises ValueError for empty, negative, or
    unparseable input, and for totals over 30 days.
    """
    if not isinstance(text, str):
        raise ValueError(f"duration must be a string, got {type(text).__name__}")
    s = text.strip().lower()
    if not s:
        raise ValueError("empty duration")

    if ":" in s:
        total = Fraction(_parse_clock(s))
    else:
        total = _parse_components(s)

    seconds = math.floor(total + Fraction(1, 2))  # round half up
    if seconds > MAX_SECONDS:
        raise ValueError(f"duration exceeds 30 days: {text!r}")
    return seconds


def format_duration(seconds: int) -> str:
    """Format whole seconds as e.g. "1h 30m" or "2d 5s".

    Largest units first (days, hours, minutes, seconds), zero units
    skipped, separated by spaces. Zero formats as "0s".
    """
    n = operator.index(seconds)
    if n < 0:
        raise ValueError("seconds must be non-negative")
    if n == 0:
        return "0s"
    days, rem = divmod(n, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts = [f"{value}{unit}" for value, unit in
             ((days, "d"), (hours, "h"), (minutes, "m"), (secs, "s")) if value]
    return " ".join(parts)
