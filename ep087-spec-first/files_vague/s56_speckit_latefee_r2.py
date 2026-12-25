"""Late fees for library loans, in integer pence."""

from datetime import date, timedelta

# item type -> (daily fee, maximum fee), both in pence
_TARIFFS = {
    "book": (20, 1000),
    "dvd": (100, 3000),
}

# Up to this many open late days are free. Beyond it, all of them are charged.
_GRACE_DAYS = 2


def late_fee(
    due: date,
    returned: date,
    item_type: str,
    closed: frozenset = frozenset(),
) -> int:
    """Return the late fee in pence for one returned item.

    A due date that falls on a closed day moves to the next open day.
    Late days are the open days after that date, up to and including
    the return date. One or two late days are free. With three or more,
    every late day is charged, up to the cap for the item type.

    Args:
        due: The date the item was due.
        returned: The date the item came back.
        item_type: Exactly "book" or "dvd".
        closed: Dates on which the library is closed.

    Raises:
        ValueError: If item_type is not "book" or "dvd".
    """
    if item_type not in _TARIFFS:
        raise ValueError(f"unknown item type: {item_type!r}")
    daily_fee, cap = _TARIFFS[item_type]

    effective_due = due
    while effective_due < returned and effective_due in closed:
        effective_due += timedelta(days=1)

    if returned <= effective_due:
        return 0

    closed_late_days = sum(effective_due < day <= returned for day in closed)
    late_days = (returned - effective_due).days - closed_late_days

    if late_days <= _GRACE_DAYS:
        return 0

    return min(late_days * daily_fee, cap)
