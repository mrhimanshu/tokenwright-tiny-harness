from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
import math


def split_bill(total: int, people: list[str], weights: dict | None = None,
               tip_percent: float = 0) -> dict:
    # --- validation ---
    if total < 0:
        raise ValueError("total must not be negative")
    if tip_percent < 0:
        raise ValueError("tip_percent must not be negative")
    if not math.isfinite(float(tip_percent)):
        raise ValueError("tip_percent must be finite")
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")

    # --- weights (missing person -> 1; unknown names rejected) ---
    if weights is None:
        weights = {}
    else:
        unknown = set(weights) - set(people)
        if unknown:
            raise ValueError(f"weights given for unknown people: {sorted(unknown)}")
    w = {}
    for p in people:
        raw = weights.get(p, 1)
        value = Fraction(str(raw))  # exact arithmetic; raises ValueError on NaN/inf/junk
        if value < 0:
            raise ValueError("weights must not be negative")
        w[p] = value
    total_weight = sum(w.values())
    if total_weight == 0:
        raise ValueError("at least one weight must be positive")

    # --- tip: percent of total, rounded half up to the penny ---
    tip_dec = (Decimal(total) * Decimal(str(tip_percent)) / Decimal(100))
    tip = int(tip_dec.quantize(Decimal(1), rounding=ROUND_HALF_UP))

    grand = total + tip

    # --- step 1: round-down shares ---
    base = {p: math.floor(Fraction(grand) * w[p] / total_weight) for p in people}

    # --- step 2: hand out leftover pennies, biggest weight first, ties by order ---
    remainder = grand - sum(base.values())
    order = sorted(range(len(people)), key=lambda i: (-w[people[i]], i))
    candidates = [people[i] for i in order if w[people[i]] > 0]
    idx = 0
    while remainder > 0:
        base[candidates[idx % len(candidates)]] += 1
        remainder -= 1
        idx += 1

    return {p: base[p] for p in people}
