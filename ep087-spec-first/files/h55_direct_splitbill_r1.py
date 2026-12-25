import math
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction


def _to_fraction(value, label):
    """Convert a numeric weight to an exact Fraction, rejecting bad values."""
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number, not bool")
    if isinstance(value, int):
        frac = Fraction(value)
    elif isinstance(value, (float, Decimal)):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"{label} must be finite")
        frac = Fraction(Decimal(str(value)))
    else:
        raise ValueError(f"{label} must be a number")
    if frac < 0:
        raise ValueError(f"{label} must not be negative")
    return frac


def split_bill(total: int, people: list[str], weights: dict | None = None, tip_percent: float = 0) -> dict:
    # --- validate total ---
    if isinstance(total, bool) or not isinstance(total, int):
        raise ValueError("total must be an integer number of pence")
    if total < 0:
        raise ValueError("total must not be negative")

    # --- validate people ---
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")

    # --- validate tip and compute it (half-up rounding to the penny) ---
    if isinstance(tip_percent, bool):
        raise ValueError("tip_percent must be a number")
    if isinstance(tip_percent, float) and not math.isfinite(tip_percent):
        raise ValueError("tip_percent must be finite")
    tp = Decimal(str(tip_percent))
    if tp < 0:
        raise ValueError("tip_percent must not be negative")
    tip = int(
        (Decimal(total) * tp / Decimal(100)).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    )
    grand_total = total + tip

    # --- resolve weights (default 1 for everyone not specified) ---
    index = {name: i for i, name in enumerate(people)}
    w = {}
    for name in people:
        if weights is not None and name in weights:
            raw = weights[name]
        else:
            raw = 1
        w[name] = _to_fraction(raw, f"weight for {name!r}")

    total_weight = sum(w.values(), Fraction(0))
    if total_weight == 0:
        raise ValueError("at least one weight must be positive")

    # --- floor each exact share ---
    result = {}
    for name in people:
        exact = Fraction(grand_total) * w[name] / total_weight
        result[name] = math.floor(exact)

    # --- hand out leftover pennies: biggest weight first, ties by people order ---
    leftover = grand_total - sum(result.values())
    order = sorted(
        (n for n in people if w[n] > 0),
        key=lambda n: (-w[n], index[n]),
    )
    for name in order[:leftover]:
        result[name] += 1

    return result
