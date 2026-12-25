"""Late fees for library items. All amounts are in integer pence."""

from datetime import date, timedelta

# item_type -> (fee per counted day, maximum fee per item)
_RATES = {
    "book": (20, 1000),
    "dvd": (100, 3000),
}

# Up to this many counted days late is free; beyond it, every late day is charged.
_GRACE_DAYS = 2

_ONE_DAY = timedelta(days=1)
_SUNDAY = 6  # date.weekday() value


def _is_closed(day: date, closed: frozenset) -> bool:
    return day.weekday() == _SUNDAY or day in closed


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """Return the fee owed, in pence, for one item.

    Sundays and dates in `closed` are never counted. A due date on a closed day
    moves forward to the next open day. An item returned on a closed day is
    charged only for the open days before it.

    Raises ValueError if `item_type` is not "book" or "dvd".
    """
    if item_type not in _RATES:
        raise ValueError(f"unknown item type: {item_type!r}")
    daily_fee, cap = _RATES[item_type]

    # Roll the due date forward to an open day (no need to go past `returned`).
    day = due
    while day < returned and _is_closed(day, closed):
        day += _ONE_DAY

    days_late = 0
    while day < returned:
        day += _ONE_DAY
        if not _is_closed(day, closed):
            days_late += 1

    if days_late <= _GRACE_DAYS:
        return 0
    return min(days_late * daily_fee, cap)
