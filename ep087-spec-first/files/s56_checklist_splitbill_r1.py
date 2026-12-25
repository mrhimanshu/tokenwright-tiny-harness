"""Bill splitting for the dinner app. All money amounts are in pence."""

from fractions import Fraction
from math import floor


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill, plus tip, between people according to their weights.

    The tip is tip_percent of total, rounded half up to the penny. Anyone
    missing from weights has weight 1. Each share is rounded down, then the
    leftover pennies go one each to the biggest weights first, with ties
    broken by order in people.

    Returns a dict of name -> pence which sums exactly to total plus tip.

    Raises ValueError for an empty people list, duplicate names, a negative
    total, tip or weight, or if every person's weight is zero.
    """
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")
    if total < 0:
        raise ValueError("total must not be negative")
    if tip_percent < 0:
        raise ValueError("tip_percent must not be negative")

    given = weights if weights is not None else {}
    # Going through str keeps decimals such as 0.1 exact.
    exact_weights = {name: Fraction(str(given.get(name, 1))) for name in people}

    if any(weight < 0 for weight in exact_weights.values()):
        raise ValueError("weights must not be negative")
    weight_sum = sum(exact_weights.values())
    if weight_sum == 0:
        raise ValueError("at least one weight must be above zero")

    exact_tip = total * Fraction(str(tip_percent)) / 100
    grand_total = total + floor(exact_tip + Fraction(1, 2))

    shares = {
        name: floor(grand_total * weight / weight_sum)
        for name, weight in exact_weights.items()
    }

    leftover = grand_total - sum(shares.values())
    # Stable sort: equal weights stay in the order they appear in people.
    by_weight = sorted(
        (name for name in people if exact_weights[name] > 0),
        key=exact_weights.__getitem__,
        reverse=True,
    )
    for name in by_weight[:leftover]:
        shares[name] += 1

    return shares
