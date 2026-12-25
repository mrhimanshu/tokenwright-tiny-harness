"""Bill splitting for the dinner app. All money amounts are in pence."""

from fractions import Fraction
from math import floor


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill plus tip between people, returning name -> pence.

    The tip is rounded half up to the penny. People not listed in ``weights``
    have weight 1. The returned shares always add up to total plus tip.

    Raises ValueError for an empty or duplicated people list, a negative
    total, tip or weight, a weight for an unknown name, or all-zero weights.
    """
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")
    if total < 0:
        raise ValueError("total must not be negative")
    if tip_percent < 0:
        raise ValueError("tip_percent must not be negative")

    weights = weights or {}
    if set(weights) - set(people):
        raise ValueError("weights contains names that are not in people")

    # Converting through str keeps decimals exact (e.g. 0.1 means 1/10),
    # so half-penny cases are not upset by binary floating point.
    exact_weights = {
        name: Fraction(str(weights.get(name, 1))) for name in people
    }
    if any(weight < 0 for weight in exact_weights.values()):
        raise ValueError("weights must not be negative")

    weight_sum = sum(exact_weights.values())
    if weight_sum == 0:
        raise ValueError("at least one weight must be above zero")

    exact_tip = total * Fraction(str(tip_percent)) / 100
    bill = total + floor(exact_tip + Fraction(1, 2))

    shares = {
        name: floor(bill * weight / weight_sum)
        for name, weight in exact_weights.items()
    }

    # There are always fewer leftover pennies than people with a positive
    # weight, so nobody with weight 0 receives one. The sort is stable, so
    # equal weights keep their order from `people`.
    leftover = bill - sum(shares.values())
    by_weight = sorted(people, key=exact_weights.get, reverse=True)
    for name in by_weight[:leftover]:
        shares[name] += 1

    return shares
