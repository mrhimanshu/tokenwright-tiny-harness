"""Late fee calculation for library loans.

Public interface:
    late_fee(due, returned, item_type, closed=frozenset()) -> int

Fee amounts are integer pence.

Rules:
- Books cost 20p per counted late day, capped at 1000p.
- DVDs cost 100p per counted late day, capped at 3000p.
- Every Sunday is closed, in addition to any dates in `closed`.
- If the due date falls on a closed day, the effective due date rolls
  forward to the next open day.
- A late day is an open day strictly after the effective due date, up to
  and including the returned date.
- A return on or before the effective due date gives 0.
- An item_type other than "book" or "dvd" raises ValueError.
- Non-date arguments for due or returned raise TypeError.
"""

from datetime import date, datetime, timedelta

# Rules as data (FR-004, FR-005, FR-006).
DAILY_RATE_PENCE = {"book": 20, "dvd": 100}
CAP_PENCE = {"book": 1000, "dvd": 3000}

_SUNDAY = 6  # date.weekday(): Monday is 0, Sunday is 6


def _is_open(day, closed):
    """Return True if the library is open on `day` (FR-003, FR-013)."""
    return day.weekday() != _SUNDAY and day not in closed


def _validate_inputs(due, returned, item_type):
    """Raise TypeError for non-date inputs and ValueError for bad item types.

    datetime is rejected because it is a subclass of date and carries a
    time of day, which would make day counting ambiguous (FR-010).
    """
    for name, value in (("due", due), ("returned", returned)):
        if not isinstance(value, date) or isinstance(value, datetime):
            raise TypeError(f"{name} must be a datetime.date, not {type(value).__name__}")
    if not isinstance(item_type, str) or item_type not in DAILY_RATE_PENCE:
        raise ValueError(
            f"item_type must be one of {sorted(DAILY_RATE_PENCE)}, got {item_type!r}"
        )


def late_fee(due, returned, item_type, closed=frozenset()):
    """Return the late fee owed for one item, in integer pence.

    Args:
        due: The date the item was due (datetime.date).
        returned: The date the item was returned (datetime.date).
        item_type: "book" or "dvd" (exact, lowercase).
        closed: Calendar dates on which the library is closed, in addition
            to Sundays. Dates outside the late period are ignored. This
            collection is only read and never modified.

    Returns:
        The fee in integer pence, never more than the cap for the item type.

    Raises:
        TypeError: If due or returned is not a datetime.date, or is a datetime.
        ValueError: If item_type is not "book" or "dvd".
    """
    _validate_inputs(due, returned, item_type)

    rate = DAILY_RATE_PENCE[item_type]
    cap = CAP_PENCE[item_type]

    # Roll the due date forward past closed days (FR-014).
    start = due
    while not _is_open(start, closed):
        start += timedelta(days=1)

    # Returned on or before the effective due date is not late (FR-007).
    if returned <= start:
        return 0

    # Count open late days strictly after `start`, up to and including
    # `returned` (FR-002, FR-003, FR-008). Stop once the cap is reached,
    # because the fee cannot grow beyond it (FR-006).
    count = 0
    day = start + timedelta(days=1)
    while day <= returned:
        if _is_open(day, closed):
            count += 1
            if count * rate >= cap:
                return cap
        day += timedelta(days=1)

    return count * rate
