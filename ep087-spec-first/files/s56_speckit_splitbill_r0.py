"""Split a dinner bill between people, exact to the penny."""

import math
from fractions import Fraction


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill, plus an optional tip, in proportion to weights.

    Args:
        total: The bill before tip, in pence.
        people: Unique names. Their order breaks ties for leftover pennies.
        weights: Optional name -> weight. Missing names have weight 1,
            and names not in ``people`` are ignored.
        tip_percent: Tip as a percentage of ``total``, rounded half up
            to the penny.

    Returns:
        A dict of name -> pence that sums exactly to total plus tip.

    Raises:
        ValueError: If ``people`` is empty or has duplicates, if ``total``
            or ``tip_percent`` is negative, if a weight is negative, if
            every weight is zero, or if a weight or the tip is not finite.
    """
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")
    if total < 0:
        raise ValueError("total must not be negative")

    # Going through str() reads 0.35 as exactly 0.35, not as its binary
    # approximation. It also raises ValueError for NaN and infinity.
    percent = Fraction(str(tip_percent))
    if percent < 0:
        raise ValueError("tip_percent must not be negative")

    supplied = {} if weights is None else weights
    shares_weight = {
        name: Fraction(str(supplied.get(name, 1))) for name in people
    }
    if any(weight < 0 for weight in shares_weight.values()):
        raise ValueError("weights must not be negative")
    weight_sum = sum(shares_weight.values())
    if weight_sum == 0:
        raise ValueError("at least one weight must be above zero")

    tip = math.floor(Fraction(total) * percent / 100 + Fraction(1, 2))
    amount = total + tip

    shares = {
        name: int(amount * shares_weight[name] // weight_sum)
        for name in people
    }

    # Heaviest first. The sort is stable, so ties keep their people order.
    # There are fewer leftover pennies than people with a positive weight,
    # so nobody with weight 0 receives one.
    leftover = amount - sum(shares.values())
    by_weight = sorted(people, key=shares_weight.__getitem__, reverse=True)
    for name in by_weight[:leftover]:
        shares[name] += 1

    return shares
