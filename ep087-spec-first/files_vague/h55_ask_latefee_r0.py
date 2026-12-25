from datetime import date, timedelta

_RATES = {
    "book": (20, 1000),   # (pence per counted late day, cap in pence)
    "dvd": (100, 3000),
}

_GRACE_DAYS = 2  # 1 or 2 counted late days cost nothing


def late_fee(due: date, returned: date, item_type: str, closed: frozenset = frozenset()) -> int:
    """Return the late fee in integer pence for an item returned on `returned`.

    Rules:
      - "book" costs 20p per counted late day, capped at 1000p.
      - "dvd" costs 100p per counted late day, capped at 3000p.
      - Sundays and dates in `closed` are not counted.
      - If `due` is a Sunday or closed, it moves forward to the next open day.
      - Returning on or before the (effective) due date costs 0.
      - 1 or 2 counted late days cost 0; from 3 counted days, all are charged.
      - The cap is applied after counting.
    """
    if item_type not in _RATES:
        raise ValueError(f"unknown item_type: {item_type!r}")
    rate, cap = _RATES[item_type]

    if returned <= due:
        return 0

    def is_open(day: date) -> bool:
        return day.weekday() != 6 and day not in closed  # weekday 6 == Sunday

    # Move the due date forward to the next open day if it isn't one.
    effective_due = due
    while not is_open(effective_due):
        effective_due += timedelta(days=1)

    # Once this many counted days are reached, the fee is already at the cap,
    # so there is no need to keep counting.
    days_to_cap = -(-cap // rate)  # ceiling division

    counted = 0
    day = effective_due + timedelta(days=1)
    while day <= returned and counted < days_to_cap:
        if is_open(day):
            counted += 1
        day += timedelta(days=1)

    if counted <= _GRACE_DAYS:
        return 0
    return min(counted * rate, cap)
