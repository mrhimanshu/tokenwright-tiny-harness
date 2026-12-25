"""Late fees for library items. All amounts are integer pence."""

from datetime import date

# Placeholder values: set these to the library's actual rates.
DAILY_FEE_PENCE = {
    "book": 20,
    "dvd": 100,
}
MAX_FEE_PENCE = 1000  # cap per item


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """Return the late fee in pence for a single item.

    Each day after `due`, up to and including `returned`, is charged unless
    its date is in `closed`. Returning on or before the due date is free.
    The total never exceeds MAX_FEE_PENCE.

    `item_type` must be "book" or "dvd" (lower case).
    `closed` is a set of `date` objects, including any regular closing days
    such as Sundays.

    Raises ValueError for an unknown item type.
    """
    if item_type not in DAILY_FEE_PENCE:
        raise ValueError(f"unknown item type: {item_type!r}")

    if returned <= due:
        return 0

    closed_days_late = sum(1 for day in closed if due < day <= returned)
    chargeable_days = (returned - due).days - closed_days_late

    return min(chargeable_days * DAILY_FEE_PENCE[item_type], MAX_FEE_PENCE)
