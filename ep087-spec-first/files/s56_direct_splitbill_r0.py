"""Bill splitting for the dinner app. All money amounts are in pence."""

from fractions import Fraction
from math import floor


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill plus tip between people, in proportion to their weights.

    Anyone not listed in weights has a weight of 1. Names in weights that are
    not in people are ignored.

    Returns a dict of name -> pence, in the order of people. The values add up
    exactly to total plus tip.

    Raises ValueError for an empty people list, duplicate names, a negative
    total, tip or weight, or if every weight is zero.
    """
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")
    if total < 0:
        raise ValueError("total must not be negative")
    if tip_percent < 0:
        raise ValueError("tip_percent must not be negative")

    if weights is None:
        weights = {}
    # Going through str keeps decimal values exact (0.1 means one tenth).
    exact = {name: Fraction(str(weights.get(name, 1))) for name in people}

    if any(weight < 0 for weight in exact.values()):
        raise ValueError("weights must not be negative")
    weight_sum = sum(exact.values())
    if weight_sum == 0:
        raise ValueError("at least one weight must be above zero")

    # Round half up (the tip is never negative).
    tip = floor(total * Fraction(str(tip_percent)) / 100 + Fraction(1, 2))
    bill = total + tip

    shares = {name: floor(bill * exact[name] / weight_sum) for name in people}

    # There are always fewer leftover pennies than people with a non-zero
    # weight, so nobody gets two and zero-weight people get none.
    leftover = bill - sum(shares.values())
    # sorted() is stable, so equal weights keep their order in people.
    by_weight = sorted(people, key=lambda name: exact[name], reverse=True)
    for name in by_weight[:leftover]:
        shares[name] += 1

    return shares
