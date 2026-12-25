"""Bill splitting for the dinner app."""

from fractions import Fraction
from math import floor


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill, plus tip, between people.

    Args:
        total: The bill in pence.
        people: Unique names of the people sharing the bill.
        weights: Optional name -> relative share. Unlisted people have
            weight 1, and names not in `people` are ignored.
        tip_percent: Tip as a percentage of the total, rounded half up
            to the penny.

    Returns:
        A dict of name -> pence, summing exactly to total plus tip.

    Raises:
        ValueError: If people is empty or has duplicate names, if total,
            tip_percent or any weight is negative, or if every weight is zero.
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
    # Going through str() makes a float such as 0.1 mean exactly one tenth.
    exact_weights = {name: Fraction(str(weights.get(name, 1))) for name in people}
    if any(weight < 0 for weight in exact_weights.values()):
        raise ValueError("weights must not be negative")

    weight_sum = sum(exact_weights.values())
    if weight_sum == 0:
        raise ValueError("at least one weight must be above zero")

    tip = floor(total * Fraction(str(tip_percent)) / 100 + Fraction(1, 2))
    bill = total + tip

    shares = {
        name: floor(bill * weight / weight_sum)
        for name, weight in exact_weights.items()
    }

    leftover = bill - sum(shares.values())
    # The sort is stable, so equal weights stay in the order of `people`.
    by_weight = sorted(people, key=exact_weights.__getitem__, reverse=True)
    for name in by_weight[:leftover]:
        shares[name] += 1

    return shares
