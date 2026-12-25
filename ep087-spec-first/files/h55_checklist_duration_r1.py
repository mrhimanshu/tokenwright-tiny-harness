"""Parse user-typed durations into seconds and format seconds for display."""

import math
import operator
import re
from fractions import Fraction

MAX_SECONDS = 30 * 24 * 60 * 60  # 30 days

# Unit spellings -> seconds per unit. Input is lowercased before matching.
_UNIT_SECONDS = {}
for _names, _secs in (
    (("w", "week", "weeks"), 7 * 86400),
    (("d", "day", "days"), 86400),
    (("h", "hr", "hrs", "hour", "hours"), 3600),
    (("m", "min", "mins", "minute", "minutes"), 60),
    (("s", "sec", "secs", "second", "seconds"), 1),
):
    for _n in _names:
        _UNIT_SECONDS[_n] = _secs

# A number (integer or decimal, e.g. "1", "1.5", ".5") followed by an optional unit.
_TOKEN = re.compile(r"\s*([0-9]+(?:\.[0-9]+)?|\.[0-9]+)\s*([a-z]*)")
_INT = re.compile(r"[0-9]+")


def _parse_units(s: str) -> Fraction:
    """Sum the exact value of a unit-style string such as '1h 30m' or '45'."""
    pos = 0
    n = len(s)
    total = Fraction(0)
    count = 0
    while True:
        while pos < n and s[pos].isspace():
            pos += 1
        if pos >= n:
            break
        m = _TOKEN.match(s, pos)
        if not m:
            raise ValueError(f"cannot parse duration: {s!r}")
        number, unit = m.group(1), m.group(2)
        if unit:
            if unit not in _UNIT_SECONDS:
                raise ValueError(f"unknown unit {unit!r} in duration")
            multiplier = _UNIT_SECONDS[unit]
        else:
            multiplier = 60  # bare number means minutes
        total += Fraction(number) * multiplier
        pos = m.end()
        count += 1
    if count == 0:
        raise ValueError("empty duration")
    return total


def _parse_clock(s: str) -> Fraction:
    """Parse 'M:SS' or 'H:MM:SS'."""
    parts = [p.strip() for p in s.split(":")]
    if len(parts) not in (2, 3):
        raise ValueError(f"cannot parse clock duration: {s!r}")
    if not all(_INT.fullmatch(p) for p in parts):
        raise ValueError(f"cannot parse clock duration: {s!r}")
    values = [int(p) for p in parts]
    if len(values) == 2:
        minutes, secs = values
        hours = 0
    else:
        hours, minutes, secs = values
        if minutes > 59:
            raise ValueError(f"minutes out of range in clock duration: {s!r}")
    if secs > 59:
        raise ValueError(f"seconds out of range in clock duration: {s!r}")
    return Fraction(hours * 3600 + minutes * 60 + secs)


def parse_duration(text: str) -> int:
    """Convert user input such as '1h 30m', '1.5h', '1:02:03', or '45' to whole seconds.

    A bare number with no unit means minutes. The total is rounded to the nearest
    second with halves rounding up. Raises ValueError for empty, negative,
    unparseable, or over-30-day input.
    """
    if not isinstance(text, str):
        raise ValueError("duration must be a string")
    s = text.strip().lower()
    if not s:
        raise ValueError("empty duration")

    if ":" in s:
        total = _parse_clock(s)
    else:
        total = _parse_units(s)

    seconds = math.floor(total + Fraction(1, 2))  # round half up
    if seconds > MAX_SECONDS:
        raise ValueError("duration exceeds 30 days")
    return int(seconds)


def format_duration(seconds: int) -> str:
    """Format whole seconds as e.g. '1h 30m', '2d 5s', or '0s'.

    Uses days, hours, minutes, and seconds, largest first, skipping zero units.
    """
    seconds = operator.index(seconds)  # rejects floats and strings with TypeError
    if seconds < 0:
        raise ValueError("duration cannot be negative")
    if seconds == 0:
        return "0s"

    parts = []
    for size, suffix in ((86400, "d"), (3600, "h"), (60, "m"), (1, "s")):
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{suffix}")
    return " ".join(parts)
