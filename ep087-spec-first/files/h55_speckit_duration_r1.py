"""Parse timer-box duration text into whole seconds and format seconds for display.

Examples:
    >>> parse_duration("1h 30m")
    5400
    >>> parse_duration("1:02:03")
    3723
    >>> parse_duration("45")
    2700
    >>> format_duration(5400)
    '1h 30m'
    >>> format_duration(0)
    '0s'
"""

import re
from decimal import ROUND_HALF_UP, Context, Decimal, InvalidOperation

MAX_SECONDS = 2_592_000  # 30 days

SECONDS_PER_UNIT = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}

UNIT_ALIASES = {
    "weeks": "w",
    "week": "w",
    "w": "w",
    "days": "d",
    "day": "d",
    "d": "d",
    "hours": "h",
    "hour": "h",
    "h": "h",
    "minutes": "m",
    "minute": "m",
    "mins": "m",
    "min": "m",
    "m": "m",
    "seconds": "s",
    "second": "s",
    "secs": "s",
    "sec": "s",
    "s": "s",
}

# Longest alternatives first so "mins" is tried before "m" and "weeks" before "w".
_UNIT_ALT = "|".join(sorted(UNIT_ALIASES, key=len, reverse=True))

_NUMBER = r"[0-9]+(?:\.[0-9]+)?"
_COMPONENT = rf"{_NUMBER}\s*(?:{_UNIT_ALT})"

_UNIT_SEQUENCE_RE = re.compile(rf"{_COMPONENT}(?:\s*{_COMPONENT})*", re.IGNORECASE)
_COMPONENT_RE = re.compile(rf"({_NUMBER})\s*({_UNIT_ALT})", re.IGNORECASE)
_BARE_RE = re.compile(_NUMBER)
_CLOCK_RE = re.compile(r"[0-9]+(?::[0-9]+){1,2}")


# ---------------------------------------------------------------------------
# Error and arithmetic helpers
# ---------------------------------------------------------------------------

def _empty_error():
    return ValueError("duration is empty")


def _negative_error():
    return ValueError("duration cannot be negative")


def _limit_error():
    return ValueError("duration exceeds 30 days")


def _unrecognized_error(text):
    return ValueError(f"unrecognized duration format: {text!r}")


def _context(length):
    """Return a Decimal context precise enough for exact arithmetic on
    input of the given length, so no digit is lost before rounding."""
    return Context(prec=2 * length + 50, rounding=ROUND_HALF_UP)


def _check_limit(total):
    """Validate an integer total against the 30-day maximum."""
    if total > MAX_SECONDS:
        raise _limit_error()
    return total


def _finish(total, ctx):
    """Round the exact Decimal total once (halves up), then apply the limit."""
    try:
        rounded = total.quantize(Decimal(1), rounding=ROUND_HALF_UP, context=ctx)
    except InvalidOperation as exc:  # pragma: no cover - safety net only
        raise ValueError("duration is out of range") from exc
    if rounded > MAX_SECONDS:
        raise _limit_error()
    return _check_limit(int(rounded))


# ---------------------------------------------------------------------------
# Parsing branches
# ---------------------------------------------------------------------------

def _parse_units(text):
    """Sum every number-unit component exactly, then round once."""
    ctx = _context(len(text))
    total = Decimal(0)
    for match in _COMPONENT_RE.finditer(text):
        canonical = UNIT_ALIASES[match.group(2).lower()]
        amount = Decimal(match.group(1))
        total = ctx.add(total, ctx.multiply(amount, SECONDS_PER_UNIT[canonical]))
    return _finish(total, ctx)


def _parse_clock(text):
    """Parse M:SS or H:MM:SS with fields after the first limited to 0-59."""
    fields = [int(part) for part in text.split(":")]
    if len(fields) == 3:
        hours, minutes, seconds = fields
        if minutes > 59 or seconds > 59:
            raise ValueError("clock fields after the first must be 0 to 59")
        total = hours * 3600 + minutes * 60 + seconds
    else:
        minutes, seconds = fields
        if seconds > 59:
            raise ValueError("clock fields after the first must be 0 to 59")
        total = minutes * 60 + seconds
    return _check_limit(total)


def _parse_bare(text):
    """A bare number with no unit means minutes."""
    ctx = _context(len(text))
    total = ctx.multiply(Decimal(text), 60)
    return _finish(total, ctx)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_duration(text: str) -> int:
    """Convert timer-box text into a whole number of seconds.

    Accepts unit components (w, d, h, m, s and long words, any case, with or
    without spaces), decimal amounts, clock style (M:SS or H:MM:SS), and a bare
    number meaning minutes. The total is rounded once, halves up, and must be
    in the range 0 to 2,592,000 inclusive.

    Raises:
        ValueError: for empty, negative, unrecognized, or over-30-day input.
        TypeError: if text is not a str (programmer error, not user text).
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a str")

    stripped = text.strip()
    if not stripped:
        raise _empty_error()
    if stripped.startswith("-"):
        raise _negative_error()
    if ":" in stripped:
        if _CLOCK_RE.fullmatch(stripped):
            return _parse_clock(stripped)
        raise _unrecognized_error(text)
    if _BARE_RE.fullmatch(stripped):
        return _parse_bare(stripped)
    if _UNIT_SEQUENCE_RE.fullmatch(stripped):
        return _parse_units(stripped)
    raise _unrecognized_error(text)


def format_duration(seconds: int) -> str:
    """Format non-negative whole seconds as largest-first d, h, m, s components.

    Zero-valued units are omitted, components are separated by single spaces,
    and 0 returns "0s". There is no weeks unit and no upper cap.

    Raises:
        ValueError: if seconds is negative.
        TypeError: if seconds is not an int (bool is rejected too).
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise _negative_error()

    days, remainder = divmod(seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, secs = divmod(remainder, 60)

    parts = [
        f"{value}{unit}"
        for value, unit in ((days, "d"), (hours, "h"), (minutes, "m"), (secs, "s"))
        if value
    ]
    return " ".join(parts) if parts else "0s"
