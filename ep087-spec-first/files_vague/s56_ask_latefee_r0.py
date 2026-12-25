"""Library late fees, in integer pence."""

from datetime import date, timedelta

__all__ = ["late_fee"]

# item_type: (daily fee, cap per item), both in pence
_RATES = {
    "book": (20, 1000),
    "dvd": (100, 3000),
}

# Up to this many counted days late costs nothing.
_GRACE_DAYS = 2

_SUNDAY = 6  # date.weekday() value
_ONE_DAY = timedelta(days=1)


def _is_closed(day: date, closed: frozenset) -> bool:
    return day.weekday() == _SUNDAY or day in closed


def late_fee(
    due: date, returned: date, item_type: str, closed: frozenset = frozenset()
) -> int:
    """Return the fee owed, in pence, for one item returned on `returned`.

    A due date falling on a closed day (any Sunday, or a date in `closed`)
    moves forward to the next open day. Each open day after the due date, up
    to and including the return date, is counted. One or two counted days are
    free; from three, every counted day is charged, up to the item's cap.

    Raises ValueError if `item_type` is not "book" or "dvd".
    """
    if item_type not in _RATES:
        raise ValueError(f"unknown item type: {item_type!r}")
    daily_fee, cap = _RATES[item_type]

    # Stopping at `returned` is enough: nothing is owed from that point on.
    day = due
    while day < returned and _is_closed(day, closed):
        day += _ONE_DAY

    days_late = 0
    # Once the cap is reached, further days cannot change the fee.
    while day < returned and days_late * daily_fee < cap:
        day += _ONE_DAY
        if not _is_closed(day, closed):
            days_late += 1

    if days_late <= _GRACE_DAYS:
        return 0
    return min(days_late * daily_fee, cap)
