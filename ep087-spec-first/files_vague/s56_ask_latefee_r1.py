"""Library late fees. All amounts are integer pence."""

from datetime import date, timedelta

# item_type -> (daily fee, cap per item)
_RATES = {
    "book": (20, 1000),
    "dvd": (100, 3000),
}

# Up to this many counted days late is free; beyond it, every counted day is charged.
_GRACE_DAYS = 2

_SUNDAY = 6  # date.weekday() value
_ONE_DAY = timedelta(days=1)


def _is_open(day: date, closed: frozenset) -> bool:
    return day.weekday() != _SUNDAY and day not in closed


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """Return the late fee in pence for a single item.

    Sundays and dates in `closed` are never charged. A due date falling on one
    of these moves forward to the next open day.

    Raises ValueError if item_type is not "book" or "dvd".
    """
    if item_type not in _RATES:
        raise ValueError(f"unknown item type: {item_type!r}")
    daily_fee, cap = _RATES[item_type]

    day = due
    while day < returned and not _is_open(day, closed):
        day += _ONE_DAY

    days_late = 0
    while day < returned:
        day += _ONE_DAY
        if _is_open(day, closed):
            days_late += 1
            if days_late * daily_fee >= cap and days_late > _GRACE_DAYS:
                return cap

    if days_late <= _GRACE_DAYS:
        return 0
    return days_late * daily_fee
