"""Bill splitting for the dinner app. All money amounts are in pence."""

from fractions import Fraction
from math import floor

__all__ = ["split_bill"]


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill, plus tip, between people according to their weights.

    The tip is rounded half up to the penny. People not listed in ``weights``
    have a weight of 1. Shares are rounded down, then leftover pennies go one
    each to the largest weights first, with ties broken by order in ``people``.

    Returns a dict of name -> pence that sums exactly to total plus tip.

    Raises ValueError for an empty or non-unique ``people`` list, a negative
    total, tip or weight, or if everyone's weight is zero.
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

    # Going through str() treats a float such as 0.1 as the decimal the caller
    # wrote, not as its binary approximation.
    exact_weights = {
        name: Fraction(str(weights.get(name, 1))) for name in people
    }
    if any(weight < 0 for weight in exact_weights.values()):
        raise ValueError("weights must not be negative")

    weight_sum = sum(exact_weights.values())
    if weight_sum == 0:
        raise ValueError("at least one person must have a non-zero weight")

    exact_tip = total * Fraction(str(tip_percent)) / 100
    tip = floor(exact_tip + Fraction(1, 2))
    amount = total + tip

    shares = {
        name: floor(amount * weight / weight_sum)
        for name, weight in exact_weights.items()
    }

    leftover = amount - sum(shares.values())
    payers = [name for name in people if exact_weights[name] > 0]
    payers.sort(key=exact_weights.__getitem__, reverse=True)
    for name in payers[:leftover]:
        shares[name] += 1

    return shares
