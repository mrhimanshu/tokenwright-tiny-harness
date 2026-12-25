"""Late fee calculation for library loans.

Amounts are integer pence.

Rules:
- Daily rates: "book" 20p, "dvd" 100p, per chargeable day.
- Caps per returned item: "book" 1000p, "dvd" 3000p.
- Chargeable days are the calendar days strictly after `due`, up to and
  including `returned`, minus any dates in `closed` inside that window.
- Grace: 2 or fewer chargeable days cost nothing. From 3 chargeable days,
  every chargeable day is charged, including the first two.
- A return on or before `due` costs nothing.

Errors:
- ValueError: item_type is not exactly "book" or "dvd".
- TypeError: due or returned is not a datetime.date (datetime is rejected),
  or closed is not iterable or contains a non-date (datetime is rejected).
"""

from datetime import date, datetime

RATES_PENCE = {"book": 20, "dvd": 100}
CAPS_PENCE = {"book": 1000, "dvd": 3000}
GRACE_DAYS = 2


def _is_plain_date(value):
    """Return True only for datetime.date values that are not datetime."""
    return isinstance(value, date) and not isinstance(value, datetime)


def late_fee(due, returned, item_type, closed=frozenset()):
    """Return the late fee owed for one returned item, in integer pence.

    Args:
        due: The date the item was due (datetime.date, not datetime).
        returned: The date the item was returned (datetime.date, not datetime).
        item_type: "book" or "dvd".
        closed: Dates on which the library was closed. Each date counts once.
            Dates outside (due, returned] have no effect. Never modified.

    Returns:
        The fee in pence, an int between 0 and the item type's cap.

    Raises:
        ValueError: If item_type is not exactly "book" or "dvd".
        TypeError: If due or returned is not a plain date, or if closed is
            not iterable or contains a value that is not a plain date.
    """
    if not isinstance(item_type, str) or item_type not in RATES_PENCE:
        raise ValueError(f"unknown item_type: {item_type!r}")

    if not _is_plain_date(due) or not _is_plain_date(returned):
        raise TypeError("due and returned must be datetime.date values")

    closed_in_window = set()
    for day in closed:
        if not _is_plain_date(day):
            raise TypeError("closed must contain only datetime.date values")
        if due < day <= returned:
            closed_in_window.add(day)

    if returned <= due:
        return 0

    chargeable = (returned - due).days - len(closed_in_window)
    if chargeable <= GRACE_DAYS:
        return 0

    return min(CAPS_PENCE[item_type], RATES_PENCE[item_type] * chargeable)
