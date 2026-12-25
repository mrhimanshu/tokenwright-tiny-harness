"""Late fees for library items, in integer pence."""

from datetime import date

# item type -> (daily fee, cap), both in pence
_RATES = {
    "book": (20, 1000),
    "dvd": (100, 3000),
}

# Fewer counted late days than this costs nothing. Once reached,
# every counted day is charged, including the earlier ones.
_MIN_CHARGEABLE_DAYS = 3


def late_fee(
    due: date,
    returned: date,
    item_type: str,
    closed: frozenset = frozenset(),
) -> int:
    """Return the fee in pence owed for one item.

    Counted days are the dates after ``due``, up to and including
    ``returned``, that are not in ``closed``. With fewer than 3 counted
    days the fee is 0. Otherwise it is the daily fee for every counted
    day, limited to the cap for the item type.

    Raises:
        ValueError: if ``item_type`` is not "book" or "dvd".
    """
    if item_type not in _RATES:
        raise ValueError(f"unsupported item type: {item_type!r}")
    daily_fee, cap = _RATES[item_type]

    closed_late_days = sum(1 for day in closed if due < day <= returned)
    counted_days = (returned - due).days - closed_late_days

    # This also covers items returned early or on time.
    if counted_days < _MIN_CHARGEABLE_DAYS:
        return 0

    return min(counted_days * daily_fee, cap)
