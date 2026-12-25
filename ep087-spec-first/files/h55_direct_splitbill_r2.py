from fractions import Fraction
import math


def _to_fraction(value, what):
    """Convert a number to an exact Fraction, rejecting nan/inf and non-numerics."""
    try:
        return Fraction(str(value))
    except (ValueError, TypeError, ZeroDivisionError):
        raise ValueError(f"{what} must be a finite number, got {value!r}")


def split_bill(total: int, people: list[str], weights: dict | None = None, tip_percent: float = 0) -> dict:
    """
    Split a bill (amounts in pence) among people.

    The tip is tip_percent of total, rounded half up to the penny, and added on.
    Each person gets the floor of their weighted share of (total + tip); leftover
    pennies are handed out one at a time to the largest weights first, with ties
    going to whoever appears first in `people`. The shares sum exactly to total + tip.

    Returns a dict mapping name -> pence.
    """
    # --- validate total and tip ---
    if isinstance(total, bool) or not isinstance(total, int):
        raise ValueError("total must be an integer number of pence")
    if total < 0:
        raise ValueError("total must not be negative")

    tp = _to_fraction(tip_percent, "tip_percent")
    if tp < 0:
        raise ValueError("tip_percent must not be negative")

    # Exact tip, rounded half up to the nearest penny (values are non-negative).
    tip_exact = Fraction(total) * tp / 100
    tip = math.floor(tip_exact + Fraction(1, 2))
    grand_total = total + tip

    # --- validate people ---
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")

    # --- resolve weights (missing people default to 1) ---
    w = []
    for name in people:
        if weights is not None and name in weights:
            raw = weights[name]
        else:
            raw = 1
        wt = _to_fraction(raw, f"weight for {name!r}")
        if wt < 0:
            raise ValueError(f"weight for {name!r} must not be negative")
        w.append(wt)

    sum_w = sum(w, Fraction(0))
    if sum_w == 0:
        raise ValueError("at least one weight must be positive")

    # --- floor each exact share ---
    shares = [math.floor(Fraction(grand_total) * wi / sum_w) for wi in w]
    leftover = grand_total - sum(shares)

    # --- hand out leftover pennies: biggest weight first, ties by order in people ---
    order = sorted(range(len(people)), key=lambda i: (-w[i], i))
    for i in order[:leftover]:
        shares[i] += 1

    return {name: shares[i] for i, name in enumerate(people)}
