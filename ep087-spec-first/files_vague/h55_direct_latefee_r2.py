from datetime import date, timedelta

# Fees are in integer pence.
DAILY_FEE_PENCE = {
    "book": 20,
    "dvd": 100,
}

# Maximum amount ever charged for one item, in integer pence.
MAX_FEE_PENCE = {
    "book": 1000,
    "dvd": 1500,
}


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """Return the late fee in integer pence for an item returned after its due date.

    Days the library is closed (members of `closed`) are not charged. The due date
    itself is not a late day; the first late day is the day after `due`. The
    return date is counted if it is a late, open day. Fees are capped at
    MAX_FEE_PENCE for the item type.
    """
    key = item_type.strip().lower() if isinstance(item_type, str) else item_type
    if key not in DAILY_FEE_PENCE:
        raise ValueError(f"unknown item type: {item_type!r}")

    if returned <= due:
        return 0

    daily = DAILY_FEE_PENCE[key]
    cap = MAX_FEE_PENCE[key]

    total = 0
    day = due + timedelta(days=1)
    while day <= returned:
        if day not in closed:
            total += daily
            if total >= cap:
                return cap
        day += timedelta(days=1)

    return min(total, cap)
