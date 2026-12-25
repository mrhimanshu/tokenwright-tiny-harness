"""Late fees for library items. All amounts are integer pence."""

from datetime import date

# Placeholder values: replace with the library's actual tariff.
DAILY_FEE_PENCE = {
    "book": 20,
    "dvd": 100,
}
CAP_PENCE = 1000  # maximum fee for a single item


def late_fee(
    due: date,
    returned: date,
    item_type: str,
    closed: frozenset = frozenset(),
) -> int:
    """Return the fee in pence for one item.

    Each day after `due`, up to and including `returned`, is charged
    unless it appears in `closed` (a set of `date` objects).
    Returning on or before the due date costs nothing.

    Raises ValueError if `item_type` is not "book" or "dvd".
    """
    if item_type not in DAILY_FEE_PENCE:
        raise ValueError(f"unknown item type: {item_type!r}")

    if returned <= due:
        return 0

    closed_while_late = sum(1 for day in closed if due < day <= returned)
    chargeable_days = (returned - due).days - closed_while_late
    return min(chargeable_days * DAILY_FEE_PENCE[item_type], CAP_PENCE)
