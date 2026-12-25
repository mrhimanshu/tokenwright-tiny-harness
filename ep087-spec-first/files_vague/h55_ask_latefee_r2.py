from datetime import date, timedelta

_RATES = {
    "book": {"pence_per_day": 20, "cap": 1000},
    "dvd": {"pence_per_day": 100, "cap": 3000},
}

_GRACE_DAYS = 2  # 1 or 2 counted late days are free


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """Return the late fee in integer pence for an item returned on `returned`.

    Counting rules:
    - Counting starts the day after the (effective) due date and runs up to and
      including the return date.
    - Sundays and dates in `closed` are not counted.
    - If the due date itself is a Sunday or closed, it moves forward to the next
      open day before counting starts.
    - 1 or 2 counted late days cost nothing; from 3 counted days, all counted
      days are charged.
    - The fee is capped per item type.
    """
    if item_type not in _RATES:
        raise ValueError(f"Unknown item_type: {item_type!r}; expected 'book' or 'dvd'")

    rate = _RATES[item_type]["pence_per_day"]
    cap = _RATES[item_type]["cap"]

    if returned <= due:
        return 0

    def is_open(day: date) -> bool:
        return day.weekday() != 6 and day not in closed  # 6 == Sunday

    # Move the due date forward to the next open day if it falls on a closed day or Sunday.
    effective_due = due
    while not is_open(effective_due):
        effective_due += timedelta(days=1)

    counted = 0
    day = effective_due + timedelta(days=1)
    while day <= returned:
        if is_open(day):
            counted += 1
        day += timedelta(days=1)

    if counted <= _GRACE_DAYS:
        return 0

    return min(counted * rate, cap)
