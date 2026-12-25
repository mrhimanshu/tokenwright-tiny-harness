"""Late-fee calculation for library loans.

All amounts are integer pence.

Rules:
  * An item is overdue for each day after its due date up to and including
    the return date.
  * Days on which the library is closed are not charged.
  * Each item type has its own daily rate, and the total fee is capped.
"""

from datetime import date

# Daily late fee per item type, in pence.
DAILY_FEE_PENCE = {
    "book": 25,
    "dvd": 100,
}

# Maximum fee for a single item, in pence.
MAX_FEE_PENCE = {
    "book": 1000,
    "dvd": 2000,
}


def late_fee(due: date, returned: date, item_type: str,
             closed: frozenset = frozenset()) -> int:
    """Return the late fee, in pence, owed for one returned item.

    Args:
        due: The date the item was due back.
        returned: The date the item was returned.
        item_type: "book" or "dvd" (case-insensitive, surrounding
            whitespace ignored).
        closed: Dates on which the library was closed. These days are not
            charged.

    Returns:
        The fee in integer pence. Zero if the item was not overdue.

    Raises:
        ValueError: If item_type is not recognised.
    """
    kind = item_type.strip().lower() if isinstance(item_type, str) else item_type
    if kind not in DAILY_FEE_PENCE:
        raise ValueError(f"unknown item type: {item_type!r}")

    if returned <= due:
        return 0

    # Days overdue: each day in (due, returned].
    overdue_days = (returned - due).days

    # Remove overdue days on which the library was closed.
    closed_days = sum(1 for d in closed if due < d <= returned)
    chargeable_days = overdue_days - closed_days
    if chargeable_days <= 0:
        return 0

    fee = chargeable_days * DAILY_FEE_PENCE[kind]
    return min(fee, MAX_FEE_PENCE[kind])
