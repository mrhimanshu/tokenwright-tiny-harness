from fractions import Fraction
from math import floor


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill, in pence, between people according to their weights.

    The tip is tip_percent of total, rounded half up to the penny. People
    missing from weights have weight 1. Names in weights that are not in
    people are ignored. The returned shares sum exactly to total plus tip.

    Raises ValueError for an empty or duplicated people list, a negative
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

    weights = weights or {}
    # Fraction(str(x)) keeps decimals such as 12.5 or 0.1 exact.
    exact = {name: Fraction(str(weights.get(name, 1))) for name in people}
    if any(weight < 0 for weight in exact.values()):
        raise ValueError("weights must not be negative")

    weight_sum = sum(exact.values())
    if weight_sum == 0:
        raise ValueError("at least one weight must be above zero")

    tip = floor(total * Fraction(str(tip_percent)) / 100 + Fraction(1, 2))
    bill = total + tip

    shares = {name: floor(bill * exact[name] / weight_sum) for name in people}
    leftover = bill - sum(shares.values())

    # sorted() is stable, so equal weights keep their order in people.
    # leftover is smaller than the number of people with a non-zero weight,
    # so nobody with weight 0 ever receives a penny.
    by_weight = sorted(people, key=lambda name: exact[name], reverse=True)
    for name in by_weight[:leftover]:
        shares[name] += 1

    return shares
