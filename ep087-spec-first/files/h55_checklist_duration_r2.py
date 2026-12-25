import math
import re
from fractions import Fraction

_MAX_SECONDS = 30 * 24 * 60 * 60  # 30 days

_UNIT_SECONDS = {
    "w": 604800, "week": 604800, "weeks": 604800,
    "d": 86400, "day": 86400, "days": 86400,
    "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
    "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
    "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,
}

_NUMBER = r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_BARE_RE = re.compile(_NUMBER, re.ASCII)
_TOKEN_RE = re.compile(r"\s*(" + _NUMBER + r")\s*([a-z]+)", re.ASCII)
_CLOCK_RE = re.compile(
    r"([0-9]+)\s*:\s*([0-9]+)(?:\s*:\s*([0-9]+))?", re.ASCII
)


def _parse_clock(s: str) -> Fraction:
    m = _CLOCK_RE.fullmatch(s)
    if not m:
        raise ValueError(f"unparseable clock duration: {s!r}")
    if m.group(3) is not None:
        hours, minutes, seconds = (int(m.group(i)) for i in (1, 2, 3))
        if minutes >= 60 or seconds >= 60:
            raise ValueError(f"minutes and seconds must be under 60: {s!r}")
        return Fraction(hours * 3600 + minutes * 60 + seconds)
    minutes, seconds = int(m.group(1)), int(m.group(2))
    if seconds >= 60:
        raise ValueError(f"seconds must be under 60: {s!r}")
    return Fraction(minutes * 60 + seconds)


def _parse_units(s: str) -> Fraction:
    total = Fraction(0)
    pos = 0
    while pos < len(s):
        m = _TOKEN_RE.match(s, pos)
        if not m:
            raise ValueError(f"unparseable duration near position {pos}: {s!r}")
        number, word = m.group(1), m.group(2)
        multiplier = _UNIT_SECONDS.get(word)
        if multiplier is None:
            raise ValueError(f"unknown unit {word!r} in {s!r}")
        total += Fraction(number) * multiplier
        pos = m.end()
    return total


def parse_duration(text: str) -> int:
    """Convert a user-typed duration into whole seconds.

    Accepts unit forms ("1h30m", "1h 30m", "1.5h", "2 hours 5 minutes"),
    clock forms ("1:30" = M:SS, "1:02:03" = H:MM:SS), and bare numbers,
    which are minutes ("45" = 2700). Raises ValueError for empty,
    negative, unparseable, or over-30-day input.
    """
    if not isinstance(text, str):
        raise ValueError(f"expected a string, got {type(text).__name__}")
    s = text.strip().lower()
    if not s:
        raise ValueError("empty duration")
    if s.startswith("-"):
        raise ValueError(f"negative durations are not allowed: {text!r}")

    if ":" in s:
        total = _parse_clock(s)
    elif _BARE_RE.fullmatch(s):
        total = Fraction(s) * 60
    else:
        total = _parse_units(s)

    seconds = math.floor(total + Fraction(1, 2))  # round half up
    if seconds > _MAX_SECONDS:
        raise ValueError(f"duration exceeds 30 days: {text!r}")
    return seconds


def format_duration(seconds: int) -> str:
    """Format whole seconds as e.g. "1h 30m", "2d 5s", or "0s".

    Largest units first (days, hours, minutes, seconds), zero units skipped.
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise ValueError(f"seconds must be an int, got {type(seconds).__name__}")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")

    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)

    parts = [
        f"{value}{unit}"
        for value, unit in ((days, "d"), (hours, "h"), (minutes, "m"), (secs, "s"))
        if value
    ]
    return " ".join(parts) or "0s"
