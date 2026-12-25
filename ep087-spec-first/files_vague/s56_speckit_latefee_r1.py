"""Library late fees, in integer pence."""

from datetime import date, timedelta

# item type -> (daily rate, cap), both in pence
_FEES = {
    "book": (20, 1000),
    "dvd": (100, 3000),
}

# Lateness of up to this many counted days is free.
_GRACE_DAYS = 2


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """Return the late fee in pence for one item.

    If ``due`` is a closed day, it moves forward to the next open day.
    Counted days are the open days after that date, up to and including
    ``returned``. One or two counted days are free. From three, every
    counted day is charged, up to the cap.

    Books cost 20p per day (cap 1000p). DVDs cost 100p per day (cap 3000p).

    Raises:
        ValueError: if ``item_type`` is not exactly "book" or "dvd".
    """
    if item_type not in _FEES:
        raise ValueError(f"unknown item type: {item_type!r}")
    daily_rate, cap = _FEES[item_type]

    # Stopping at the return date also avoids stepping past date.max.
    effective_due = due
    while effective_due < returned and effective_due in closed:
        effective_due += timedelta(days=1)

    if returned <= effective_due:
        return 0

    closed_days_late = sum(1 for day in closed if effective_due < day <= returned)
    counted_days = (returned - effective_due).days - closed_days_late

    if counted_days <= _GRACE_DAYS:
        return 0

    return min(counted_days * daily_rate, cap)
