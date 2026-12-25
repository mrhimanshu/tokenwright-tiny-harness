import math
from fractions import Fraction


def _to_fraction(value, name):
    """Convert a finite int/float to an exact Fraction (via its decimal string)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number, got {type(value).__name__}")
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return Fraction(str(value))


def split_bill(total: int, people: list[str], weights: dict | None = None,
               tip_percent: float = 0) -> dict:
    """Split a bill (in pence) plus a tip among people.

    - The tip is tip_percent% of total, rounded half up to the penny, and added on.
    - Shares are proportional to weights (default: everyone equal). Weight 0 pays nothing.
    - Shares sum exactly to total + tip: each person gets the rounded-down share,
      then leftover pennies go one at a time to the largest weights first,
      with ties broken by order in `people`.
    - Returns a dict mapping name -> pence, in the order of `people`.
    """
    # --- validation -------------------------------------------------------
    if isinstance(total, bool) or not isinstance(total, int):
        raise TypeError("total must be an int (pence)")
    if total < 0:
        raise ValueError("total must not be negative")

    pct = _to_fraction(tip_percent, "tip_percent")
    if pct < 0:
        raise ValueError("tip_percent must not be negative")

    people = list(people)
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")

    if weights is None:
        raw_weights = {p: 1 for p in people}
    else:
        raw_weights = {p: weights.get(p, 1) for p in people}

    ws = []
    for p in people:
        w = _to_fraction(raw_weights[p], f"weight for {p!r}")
        if w < 0:
            raise ValueError(f"weight for {p!r} must not be negative")
        ws.append(w)

    total_weight = sum(ws)
    if total_weight == 0:
        raise ValueError("at least one weight must be positive")

    # --- tip (exact, rounded half up) ------------------------------------
    tip = math.floor(Fraction(total) * pct / 100 + Fraction(1, 2))
    grand = total + tip

    # --- proportional shares, rounded down first -------------------------
    shares = [math.floor(grand * w / total_weight) for w in ws]
    leftover = grand - sum(shares)

    # --- hand out leftover pennies: biggest weight first, ties by position
    order = sorted(range(len(people)), key=lambda i: (-ws[i], i))
    for i in order[:leftover]:
        shares[i] += 1

    return {p: shares[i] for i, p in enumerate(people)}
