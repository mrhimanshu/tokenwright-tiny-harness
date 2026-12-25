"""Library late fee calculation.

Rules (from the clarified spec):
- Books accrue 20p per charged day, capped at 1000p.
- DVDs accrue 100p per charged day, capped at 3000p.
- A late day is a calendar day strictly after the due date, up to and
  including the returned date.
- Closed dates (including the return day) are not counted.
- The first two counted late days are free (GRACE_DAYS).
- Returning on or before the due date costs 0.
- Amounts are integer pence.
"""

from datetime import date

RATE_PENCE = {"book": 20, "dvd": 100}
CAP_PENCE = {"book": 1000, "dvd": 3000}
GRACE_DAYS = 2


def late_fee(due: date, returned: date, item_type: str,
             closed: frozenset = frozenset()) -> int:
    """Return the late fee owed, in integer pence.

    Raises ValueError if item_type is not exactly "book" or "dvd".
    The closed collection is read but never modified.
    """
    if not isinstance(item_type, str) or item_type not in RATE_PENCE:
        raise ValueError(f"unsupported item type: {item_type!r}")

    total = (returned - due).days
    if total <= 0:
        return 0

    # Set comprehension so duplicate closure dates are counted once.
    closed_in_window = {d for d in closed if due < d <= returned}
    counted = total - len(closed_in_window)
    charged = max(0, counted - GRACE_DAYS)
    return min(charged * RATE_PENCE[item_type], CAP_PENCE[item_type])
