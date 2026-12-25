import math
import operator
import re
from fractions import Fraction

_MAX_SECONDS = 30 * 24 * 3600

_UNIT_SECONDS = {
    "w": 604800, "week": 604800, "weeks": 604800,
    "d": 86400, "day": 86400, "days": 86400,
    "h": 3600, "hr": 3600, "hrs": 3600, "hour": 3600, "hours": 3600,
    "m": 60, "min": 60, "mins": 60, "minute": 60, "minutes": 60,
    "s": 1, "sec": 1, "secs": 1, "second": 1, "seconds": 1,
}

_NUM = r"([0-9]+(?:\.[0-9]+)?|\.[0-9]+)"
_PAIR_RE = re.compile(r"\s*" + _NUM + r"\s*([a-z]+)")
_BARE_NUM_RE = re.compile(_NUM)
_CLOCK_PART_RE = re.compile(r"[0-9]+")


def _to_fraction(num: str) -> Fraction:
    if num.startswith("."):
        num = "0" + num
    return Fraction(num)


def _round_half_up(value: Fraction) -> int:
    return math.floor(value + Fraction(1, 2))


def _parse_clock(s: str) -> Fraction:
    parts = [p.strip() for p in s.split(":")]
    if len(parts) not in (2, 3):
        raise ValueError(f"invalid clock format: {s!r}")
    for p in parts:
        if not _CLOCK_PART_RE.fullmatch(p):
            raise ValueError(f"invalid clock format: {s!r}")
    nums = [int(p) for p in parts]
    if any(x >= 60 for x in nums[1:]):
        raise ValueError(f"minutes and seconds must be below 60: {s!r}")
    if len(nums) == 2:
        minutes, seconds = nums
        return Fraction(minutes * 60 + seconds)
    hours, minutes, seconds = nums
    return Fraction(hours * 3600 + minutes * 60 + seconds)


def _parse_compound(s: str) -> Fraction:
    total = Fraction(0)
    pos = 0
    n = len(s)
    while pos < n:
        if s[pos].isspace():
            pos += 1
            continue
        m = _PAIR_RE.match(s, pos)
        if not m:
            raise ValueError(f"unparseable duration: {s!r}")
        unit = _UNIT_SECONDS.get(m.group(2))
        if unit is None:
            raise ValueError(f"unknown unit {m.group(2)!r} in {s!r}")
        total += _to_fraction(m.group(1)) * unit
        pos = m.end()
    return total


def parse_duration(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("duration must be a string")
    s = text.strip().lower()
    if not s:
        raise ValueError("empty duration")

    if ":" in s:
        total = _parse_clock(s)
    else:
        bare = _BARE_NUM_RE.fullmatch(s)
        if bare:
            # A bare number with no unit means minutes.
            total = _to_fraction(bare.group(1)) * 60
        else:
            total = _parse_compound(s)

    seconds = _round_half_up(total)
    if seconds > _MAX_SECONDS:
        raise ValueError("duration exceeds 30 days")
    return seconds


def format_duration(seconds: int) -> str:
    n = operator.index(seconds)
    if n < 0:
        raise ValueError("negative durations cannot be formatted")
    if n == 0:
        return "0s"
    parts = []
    for size, label in ((86400, "d"), (3600, "h"), (60, "m"), (1, "s")):
        q, n = divmod(n, size)
        if q:
            parts.append(f"{q}{label}")
    return " ".join(parts)
