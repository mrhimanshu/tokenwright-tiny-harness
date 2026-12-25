import math
import re
from fractions import Fraction

__all__ = ["parse_duration", "format_duration"]

MAX_SECONDS = 30 * 24 * 60 * 60

_UNIT_SECONDS = {}
for _names, _factor in (
    (("w", "wk", "wks", "week", "weeks"), 7 * 86400),
    (("d", "day", "days"), 86400),
    (("h", "hr", "hrs", "hour", "hours"), 3600),
    (("m", "min", "mins", "minute", "minutes"), 60),
    (("s", "sec", "secs", "second", "seconds"), 1),
):
    for _name in _names:
        _UNIT_SECONDS[_name] = _factor

# A number (integer or decimal). The lookahead stops things like "1.5.5h".
_NUM_RE = re.compile(r"(\d+(?:\.\d+)?|\.\d+)(?![\d.])")
_WORD_RE = re.compile(r"[a-z]*")
_INT_RE = re.compile(r"\d+")


def _parse_clock(text: str) -> int:
    parts = [p.strip() for p in text.split(":")]
    if len(parts) not in (2, 3):
        raise ValueError(f"invalid clock format: {text!r}")
    if not all(_INT_RE.fullmatch(p) for p in parts):
        raise ValueError(f"invalid clock format: {text!r}")
    values = [int(p) for p in parts]
    if len(values) == 3:
        hours, minutes, seconds = values
        if minutes >= 60 or seconds >= 60:
            raise ValueError(f"invalid clock format: {text!r}")
        return hours * 3600 + minutes * 60 + seconds
    minutes, seconds = values
    if seconds >= 60:
        raise ValueError(f"invalid clock format: {text!r}")
    return minutes * 60 + seconds


def _parse_units(text: str) -> Fraction:
    total = Fraction(0)
    count = 0
    pos = 0
    n = len(text)
    while pos < n:
        if text[pos].isspace():
            pos += 1
            continue
        num = _NUM_RE.match(text, pos)
        if not num:
            raise ValueError(f"cannot parse duration: {text!r}")
        pos = num.end()
        while pos < n and text[pos].isspace():
            pos += 1
        word_match = _WORD_RE.match(text, pos)
        word = word_match.group()
        pos = word_match.end()
        if word == "":
            factor = 60  # bare number means minutes
        else:
            if word not in _UNIT_SECONDS:
                raise ValueError(f"unknown unit {word!r} in {text!r}")
            factor = _UNIT_SECONDS[word]
        total += Fraction(num.group(1)) * factor
        count += 1
    if count == 0:
        raise ValueError("no duration found")
    return total


def parse_duration(text: str) -> int:
    """Convert a user-typed duration into whole seconds.

    Accepts unit forms ("1h30m", "1h 30m", "1.5h", "2 hours 5 minutes"),
    clock forms ("1:30" = M:SS, "1:02:03" = H:MM:SS), and bare numbers
    (interpreted as minutes). Results are rounded to the nearest second,
    halves rounding up. Raises ValueError for empty, negative, malformed,
    or over-30-day input.
    """
    if not isinstance(text, str):
        raise ValueError("duration must be a string")
    s = text.strip().lower()
    if not s:
        raise ValueError("empty duration")

    if ":" in s:
        total = Fraction(_parse_clock(s))
    else:
        total = _parse_units(s)

    seconds = math.floor(total + Fraction(1, 2))
    if seconds > MAX_SECONDS:
        raise ValueError("duration exceeds 30 days")
    return seconds


def format_duration(seconds: int) -> str:
    """Format whole seconds as e.g. "1h 30m", "2d 5s", or "0s".

    Uses days as the largest unit, skips zero units, and separates
    units with spaces.
    """
    seconds = int(seconds)
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    if seconds == 0:
        return "0s"
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if secs:
        parts.append(f"{secs}s")
    return " ".join(parts)
