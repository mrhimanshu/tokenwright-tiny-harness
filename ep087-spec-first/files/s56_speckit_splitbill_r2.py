"""Split a dinner bill, in whole pence, among a group of people."""

import math
from fractions import Fraction


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Return a dict mapping each name in ``people`` to the pence they owe.

    The tip is ``tip_percent`` of ``total``, rounded half up to the penny, and
    is added to the total. The result is split in proportion to ``weights``;
    anyone not listed there has weight 1, and names not in ``people`` are
    ignored.

    Each share is first rounded down. Leftover pennies are then handed out one
    at a time, biggest weight first, with equal weights taken in the order they
    appear in ``people``. The shares sum exactly to the total plus tip.

    Floats are read as their written decimal values (1.15 means 115/100).

    Raises:
        ValueError: if ``people`` is empty or has duplicate names, if
            ``total``, ``tip_percent`` or a person's weight is negative, or if
            every person's weight is zero.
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
    exact_weights = {name: Fraction(str(given.get(name, 1))) for name in people}

    if any(weight < 0 for weight in exact_weights.values()):
        raise ValueError("weights must not be negative")
    weight_sum = sum(exact_weights.values())
    if weight_sum == 0:
        raise ValueError("at least one weight must be greater than zero")

    exact_tip = Fraction(total) * Fraction(str(tip_percent)) / 100
    amount = total + math.floor(exact_tip + Fraction(1, 2))

    shares = {
        name: math.floor(amount * exact_weights[name] / weight_sum)
        for name in people
    }

    # The sort is stable, so equal weights keep their order in people.
    # There are fewer leftover pennies than people with a positive weight,
    # so nobody with weight 0 receives one.
    leftover = amount - sum(shares.values())
    by_weight = sorted(people, key=exact_weights.__getitem__, reverse=True)
    for name in by_weight[:leftover]:
        shares[name] += 1

    return shares
