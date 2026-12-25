"""Late fees for library items. All amounts are integer pence."""

from datetime import date

# Placeholder values: set these to match the library's policy.
DAILY_FEE_PENCE = {
    "book": 20,
    "dvd": 100,
}
CAP_PENCE = 1000  # maximum fee per item


def late_fee(
    due: date,
    returned: date,
    item_type: str,
    closed: frozenset = frozenset(),
) -> int:
    """Return the late fee in pence for a single item.

    Each day after `due`, up to and including `returned`, is charged
    unless its date is in `closed`. The due date itself is free, and the
    total never exceeds CAP_PENCE.

    `item_type` must be "book" or "dvd" (lower case).
    `closed` is a set of `date` objects, so regular closures such as
    Sundays must be listed as individual dates.

    Raises ValueError for an unknown item type.
    """
    if item_type not in DAILY_FEE_PENCE:
        raise ValueError(f"unknown item type: {item_type!r}")

    if returned <= due:
        return 0

    closed_late_days = sum(1 for day in closed if due < day <= returned)
    chargeable_days = (returned - due).days - closed_late_days

    return min(chargeable_days * DAILY_FEE_PENCE[item_type], CAP_PENCE)
