"""Parse timer-box duration text into whole seconds and format seconds for display.

Accepted input for parse_duration:
  * Unit notation: "1h30m", "1h 30m", "1H 30M", "2 hours 5 minutes", "1.5h",
    "30m 1h", "1 day", "3 mins", "10 secs", "1 week". Units: w, d, h, m, s and
    the long-form words listed in _UNIT_SECONDS. Case-insensitive.
  * Clock notation: "M:SS" or "H:MM:SS", for example "1:30" or "1:02:03".
    Minute and second fields (except the leading field) are 0 to 59.
  * A bare number, which means minutes: "45", "1.5", "0".

Numbers are summed exactly with Fraction. The total is rounded once, half-up,
to the nearest whole second. Totals above 30 days raise ValueError.
"""

import math
import re
from fractions import Fraction

MAX_SECONDS = 2_592_000  # 30 days, inclusive upper bound for parse_duration
MAX_INPUT_LENGTH = 1000  # guards against absurdly long input

SECONDS_PER_UNIT = {
    "w": 604800, "week": 604800, "weeks": 604800,
    "d": 86400, "day": 86400, "days": 86400,
    "h": 3600, "hour": 3600, "hours": 3600,
    "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
    "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,
}

_NUMBER_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_INT_RE = re.compile(r"[0-9]+")
_WORD_RE = re.compile(r"[a-z]+")
_SPACE_RE = re.compile(r"\s*")


def _normalize(text: object) -> str:
    """Validate type, strip surrounding whitespace, lowercase, reject empty input."""
    if not isinstance(text, str):
        raise ValueError("duration must be a string")
    s = text.strip().lower()
    if not s:
        raise ValueError("empty duration")
    if len(s) > MAX_INPUT_LENGTH:
        raise ValueError("duration text is too long")
    return s


def _round_half_up(total: Fraction) -> int:
    """Round a non-negative exact total to the nearest integer, halves up."""
    return math.floor(total + Fraction(1, 2))


def _parse_clock(s: str) -> Fraction:
    """Parse M:SS or H:MM:SS. Only the leading field is unbounded."""
    fields = s.split(":")
    if len(fields) not in (2, 3):
        raise ValueError(f"invalid clock duration: {s!r}")
    for field in fields:
        if not _INT_RE.fullmatch(field):
            raise ValueError(f"invalid clock duration: {s!r}")
    values = [int(f) for f in fields]

    if len(values) == 3:
        hours, minutes, seconds = values
        if minutes > 59 or seconds > 59:
            raise ValueError("clock minutes and seconds must be 0 to 59")
        total = hours * 3600 + minutes * 60 + seconds
    else:
        minutes, seconds = values
        if seconds > 59:
            raise ValueError("clock seconds must be 0 to 59")
        total = minutes * 60 + seconds
    return Fraction(total)


def _parse_bare(s: str) -> Fraction:
    """A lone number with no unit is minutes."""
    return Fraction(s) * 60


def _parse_units(s: str) -> Fraction:
    """Parse one or more number-and-unit parts, in any order, with optional spaces."""
    pos = 0
    end = len(s)
    total = Fraction(0)
    while True:
        pos = _SPACE_RE.match(s, pos).end()
        if pos == end:
            break

        number = _NUMBER_RE.match(s, pos)
        if number is None:
            raise ValueError(f"cannot parse duration: {s!r}")
        pos = _SPACE_RE.match(s, number.end()).end()

        word = _WORD_RE.match(s, pos)
        if word is None or word.group() not in SECONDS_PER_UNIT:
            raise ValueError(f"unknown or missing unit in duration: {s!r}")
        pos = word.end()

        total += Fraction(number.group()) * SECONDS_PER_UNIT[word.group()]
    return total


def parse_duration(text: str) -> int:
    """Convert user-typed duration text into whole seconds.

    Accepts unit notation ("1h 30m", "2 hours 5 minutes", "1.5h"), clock
    notation ("1:30" as M:SS, "1:02:03" as H:MM:SS), and a bare number, which
    is read as minutes ("45"). Matching is case-insensitive and surrounding
    whitespace is ignored. The exact total is rounded once, halves up.

    Raises ValueError for empty, negative, signed, or unparseable input, and
    for any total above 30 days (2,592,000 seconds).
    """
    s = _normalize(text)

    if s[0] in "+-":
        raise ValueError("signed durations are not allowed")

    if ":" in s:
        total = _parse_clock(s)
    elif _NUMBER_RE.fullmatch(s):
        total = _parse_bare(s)
    else:
        total = _parse_units(s)

    seconds = _round_half_up(total)
    if seconds > MAX_SECONDS:
        raise ValueError("duration exceeds 30 days")
    return seconds


def format_duration(seconds: int) -> str:
    """Render a non-negative whole number of seconds in compact form.

    Uses days, hours, minutes, and seconds, largest first. Zero units are
    omitted and the rest are joined with single spaces, for example "1h 30m"
    or "2d 5s". Weeks are never produced, and 0 becomes "0s". The 30-day
    parse limit does not apply here.

    Raises ValueError for non-integer or negative input.
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise ValueError("seconds must be an integer")
    if seconds < 0:
        raise ValueError("seconds must not be negative")

    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)

    parts = [
        f"{value}{unit}"
        for value, unit in ((days, "d"), (hours, "h"), (minutes, "m"), (secs, "s"))
        if value
    ]
    return " ".join(parts) if parts else "0s"
