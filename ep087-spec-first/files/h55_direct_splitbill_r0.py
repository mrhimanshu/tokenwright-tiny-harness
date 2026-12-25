import math
from fractions import Fraction


def split_bill(total: int, people: list[str], weights: dict | None = None, tip_percent: float = 0) -> dict:
    """
    Split a bill (in pence) between people.

    - The tip is tip_percent of total, rounded half up to the penny, and added on.
    - By default everyone pays equally. `weights` (name -> number) changes each
      person's share proportionally; a weight of 0 pays nothing. People missing
      from `weights` default to weight 1.
    - Shares sum exactly to total + tip. Each person first gets the rounded-down
      amount; leftover pennies go one at a time to the biggest weights first,
      with ties broken by order in `people`.

    Returns a dict mapping name -> pence, in the order of `people`.
    """
    # --- validate total ---
    if isinstance(total, bool) or not isinstance(total, int):
        raise TypeError("total must be an int number of pence")
    if total < 0:
        raise ValueError("total must not be negative")

    # --- validate tip_percent ---
    if isinstance(tip_percent, bool):
        raise TypeError("tip_percent must be a number")
    if not isinstance(tip_percent, (int, float)):
        raise TypeError("tip_percent must be a number")
    if isinstance(tip_percent, float) and not math.isfinite(tip_percent):
        raise ValueError("tip_percent must be finite")
    if tip_percent < 0:
        raise ValueError("tip_percent must not be negative")

    # --- validate people ---
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")

    # --- tip: exact rational arithmetic, rounded half up to the penny ---
    tip_rate = Fraction(str(tip_percent)) / 100
    raw_tip = Fraction(total) * tip_rate
    tip = math.floor(raw_tip + Fraction(1, 2))  # non-negative, so this is half-up
    grand_total = total + tip

    # --- weights ---
    if weights is None:
        weights = {}
    unknown = [k for k in weights if k not in people]
    if unknown:
        raise ValueError(f"weights given for unknown people: {unknown!r}")

    w_list = []
    for name in people:
        raw = weights.get(name, 1)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            raise TypeError(f"weight for {name!r} must be a number")
        if isinstance(raw, float) and not math.isfinite(raw):
            raise ValueError(f"weight for {name!r} must be finite")
        if raw < 0:
            raise ValueError(f"weight for {name!r} must not be negative")
        w_list.append(Fraction(str(raw)))

    weight_sum = sum(w_list, Fraction(0))
    if weight_sum == 0:
        raise ValueError("at least one weight must be positive")

    # --- floor shares ---
    shares = []
    for w in w_list:
        exact = Fraction(grand_total) * w / weight_sum
        shares.append(math.floor(exact))

    leftover = grand_total - sum(shares)

    # --- hand out leftover pennies: biggest weight first, ties by order in people ---
    order = sorted(
        (i for i in range(len(people)) if w_list[i] > 0),
        key=lambda i: (-w_list[i], i),
    )
    for i in order[:leftover]:
        shares[i] += 1

    return {name: shares[i] for i, name in enumerate(people)}
