"""Split a dinner bill, plus tip, between uniquely named diners."""

import math
from fractions import Fraction

__all__ = ["split_bill"]


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill and its tip between people, exactly to the penny.

    Args:
        total: Bill total in pence, before the tip.
        people: Unique diner names. Their order breaks ties between equal
            weights when leftover pennies are handed out.
        weights: Optional mapping of name to relative share. Missing names
            have weight 1 and names not in ``people`` are ignored.
        tip_percent: Tip as a percentage of ``total``. The tip is rounded
            half up to the nearest penny.

    Returns:
        A dict mapping each name to the pence they pay. The amounts add up
        to ``total`` plus the rounded tip.

    Raises:
        ValueError: If ``people`` is empty or has duplicate names, if
            ``total``, ``tip_percent`` or a diner's weight is negative, or if
            every diner's weight is zero.
    """
    if not people:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")
    if total < 0:
        raise ValueError("total must not be negative")
    if tip_percent < 0:
        raise ValueError("tip_percent must not be negative")

    given = {} if weights is None else weights
    # Going through str() treats a float such as 1.15 as the decimal written,
    # not as its binary approximation.
    shares_of = [Fraction(str(given.get(name, 1))) for name in people]

    if any(weight < 0 for weight in shares_of):
        raise ValueError("weights must not be negative")
    weight_sum = sum(shares_of)
    if weight_sum == 0:
        raise ValueError("at least one weight must be greater than zero")

    tip = math.floor(total * Fraction(str(tip_percent)) / 100 + Fraction(1, 2))
    grand_total = total + tip

    amounts = [grand_total * weight // weight_sum for weight in shares_of]
    leftover = grand_total - sum(amounts)

    # The sort is stable, so equal weights keep their order in people.
    # leftover is smaller than the number of diners with a positive weight,
    # so a zero-weight diner never receives a penny.
    by_weight = sorted(
        range(len(people)), key=lambda i: shares_of[i], reverse=True
    )
    for i in by_weight[:leftover]:
        amounts[i] += 1

    return dict(zip(people, amounts))
