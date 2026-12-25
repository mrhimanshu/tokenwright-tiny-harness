from datetime import date, timedelta

_RATES = {"book": 20, "dvd": 100}
_CAPS = {"book": 1000, "dvd": 3000}
_GRACE_DAYS = 2


def _is_open(day: date, closed: frozenset) -> bool:
    """A day is open if it is not a Sunday and not in the closed set."""
    return day.weekday() != 6 and day not in closed


def _next_open_day(day: date, closed: frozenset) -> date:
    """Return `day` if it is open, otherwise the next open day after it."""
    while not _is_open(day, closed):
        day += timedelta(days=1)
    return day


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """
    Return the late fee in whole pence for an item returned on `returned`
    that was due on `due`.

    Rules:
    - item_type must be exactly "book" or "dvd"; otherwise ValueError.
    - Books cost 20p per counted late day, capped at 1000p.
    - DVDs cost 100p per counted late day, capped at 3000p.
    - Sundays are never counted, and dates in `closed` are never counted.
    - If the due date is a Sunday or closed day, it moves forward to the
      next open day before counting.
    - Returning on or before the effective due date costs nothing.
    - Items 1 or 2 counted days late cost nothing; from 3 counted days late,
      all counted late days are charged, including the first two.
    """
    if item_type not in _RATES:
        raise ValueError(f"Unknown item type: {item_type!r}")

    rate = _RATES[item_type]
    cap = _CAPS[item_type]

    effective_due = _next_open_day(due, closed)

    counted_late_days = 0
    day = effective_due + timedelta(days=1)
    while day <= returned:
        if _is_open(day, closed):
            counted_late_days += 1
        day += timedelta(days=1)

    if counted_late_days <= _GRACE_DAYS:
        return 0

    return min(counted_late_days * rate, cap)
