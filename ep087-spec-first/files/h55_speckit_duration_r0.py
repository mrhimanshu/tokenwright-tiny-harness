"""Parse timer-box duration text into whole seconds, and format seconds for display.

Public API:
    parse_duration(text: str) -> int
    format_duration(seconds: int) -> str
"""

import re
from decimal import Decimal, ROUND_HALF_UP, localcontext

__all__ = ["parse_duration", "format_duration", "MAX_SECONDS", "UNIT_FACTORS"]

# 30 days, inclusive upper bound on any parsed total.
MAX_SECONDS = 2_592_000

# Every accepted lowercase unit spelling and its value in seconds.
UNIT_FACTORS = {
    "w": 604800, "week": 604800, "weeks": 604800,
    "d": 86400, "day": 86400, "days": 86400,
    "h": 3600, "hour": 3600, "hours": 3600,
    "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
    "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,
}

# ASCII-only amount: digits, with an optional decimal part that needs digits on both sides.
_AMOUNT = r"[0-9]+(?:\.[0-9]+)?"

# One "<amount><optional spaces><unit word>" component.
_COMPONENT_RE = re.compile(r"(" + _AMOUNT + r")[ \t]*([a-z]+)")

# Whole input that is a bare amount, read as minutes.
_BARE_RE = re.compile(_AMOUNT)

# Clock forms. M:SS allows any number of minutes digits (FR-011); fields are otherwise 1-2 digits.
_CLOCK_MS_RE = re.compile(r"([0-9]+):([0-9]{1,2})")
_CLOCK_HMS_RE = re.compile(r"([0-9]{1,2}):([0-9]{1,2}):([0-9]{1,2})")


def parse_duration(text: str) -> int:
    """Convert user-typed duration text into a whole number of seconds.

    Accepted forms (case-insensitive, whitespace around units and components is optional):
      - Unit components: "1h30m", "1h 30m", "1.5h", "2 hours 5 minutes", "1 day", "3 mins".
        Units: w/week(s), d/day(s), h/hour(s), m/min(s)/minute(s), s/sec(s)/second(s).
        Components may appear in any order and may repeat; they are summed.
      - Clock: "M:SS" (minutes may have any number of digits) and "H:MM:SS"
        (hours and minutes are 1-2 digits; minutes 0-59). Seconds are 0-59.
      - Bare number: "45" or "1.5", read as minutes.

    Decimal amounts are summed exactly, then the total is rounded once to the
    nearest whole second, with halves rounding up.

    Raises:
        TypeError: if text is not a str.
        ValueError: if the text is empty, negative, unparseable, or totals more
            than 30 days (2,592,000 seconds) after rounding.
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a str")

    s = text.strip()
    if not s:
        raise ValueError("empty duration")
    if not s.isascii():
        raise ValueError(f"unparseable duration: {text!r}")

    s = s.lower()
    if "-" in s:
        raise ValueError("negative durations are not allowed")

    # Use a context whose precision exceeds the input length so no digit is lost.
    with localcontext() as ctx:
        ctx.prec = len(s) + 40
        if ":" in s:
            total = _parse_clock(s)
        elif _BARE_RE.fullmatch(s):
            total = Decimal(s) * 60
        else:
            total = _parse_components(s)

    rounded = _round_half_up(total)
    if rounded > MAX_SECONDS:
        raise ValueError("duration exceeds 30 days")
    return rounded


def format_duration(seconds: int) -> str:
    """Format a non-negative whole number of seconds for display.

    Output lists days, hours, minutes, and seconds in that order, omits zero
    units, and separates units with single spaces. Days are the largest unit
    (no weeks). Zero is "0s". Values above 30 days are formatted, not capped.

    Examples: 5400 -> "1h 30m", 172805 -> "2d 5s", 691200 -> "8d", 0 -> "0s".

    Raises:
        TypeError: if seconds is not an int (bool is rejected).
        ValueError: if seconds is negative.
    """
    if type(seconds) is not int:
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")

    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)

    parts = []
    for value, unit in ((days, "d"), (hours, "h"), (minutes, "m"), (secs, "s")):
        if value:
            parts.append(f"{value}{unit}")
    return " ".join(parts) if parts else "0s"


def _parse_clock(s: str) -> Decimal:
    """Parse "M:SS" or "H:MM:SS" (already lowercased and stripped) into seconds."""
    m = _CLOCK_HMS_RE.fullmatch(s)
    if m:
        hours, minutes, seconds = (Decimal(g) for g in m.groups())
        if minutes > 59 or seconds > 59:
            raise ValueError(f"clock minutes and seconds must be 0-59: {s!r}")
        return hours * 3600 + minutes * 60 + seconds

    m = _CLOCK_MS_RE.fullmatch(s)
    if m:
        minutes, seconds = (Decimal(g) for g in m.groups())
        if seconds > 59:
            raise ValueError(f"clock seconds must be 0-59: {s!r}")
        return minutes * 60 + seconds

    raise ValueError(f"malformed clock duration: {s!r}")


def _parse_components(s: str) -> Decimal:
    """Parse one or more unit components (lowercased, stripped) and return the exact total."""
    total = Decimal(0)
    pos = 0
    n = len(s)
    while pos < n:
        if s[pos] in " \t":
            pos += 1
            continue
        m = _COMPONENT_RE.match(s, pos)
        if m is None or m.group(2) not in UNIT_FACTORS:
            raise ValueError(f"unparseable duration at position {pos}: {s!r}")
        total += Decimal(m.group(1)) * UNIT_FACTORS[m.group(2)]
        pos = m.end()
    return total


def _round_half_up(total: Decimal) -> int:
    """Round a non-negative exact total to the nearest integer, halves rounding up."""
    return int(total.to_integral_value(rounding=ROUND_HALF_UP))
