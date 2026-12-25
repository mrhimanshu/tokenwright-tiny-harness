from datetime import date, timedelta

# Daily late fees, in integer pence.
DAILY_FEE_PENCE = {
    "book": 25,
    "dvd": 100,
}

# Maximum late fee for a single item, in integer pence.
CAP_PENCE = 1000


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """Return the late fee owed, in integer pence, for an item returned late.

    - Items returned on or before the due date incur no fee.
    - The fee is charged per overdue day, counting days after the due date
      up to and including the return date.
    - Days on which the library is closed (contained in ``closed``) are not charged.
    - The total is capped at CAP_PENCE.
    - Raises ValueError for an unknown item type.
    """
    key = item_type.strip().lower() if isinstance(item_type, str) else item_type
    if key not in DAILY_FEE_PENCE:
        raise ValueError(f"unknown item type: {item_type!r}")
    daily = DAILY_FEE_PENCE[key]

    if returned <= due:
        return 0

    total = 0
    day = due + timedelta(days=1)
    while day <= returned:
        if day not in closed:
            total += daily
            if total >= CAP_PENCE:
                return CAP_PENCE
        day += timedelta(days=1)

    return min(total, CAP_PENCE)
