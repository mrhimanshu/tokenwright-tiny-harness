"""Split a restaurant bill between diners, in whole pence.

Usage:

    >>> split_bill(1000, ["Ann", "Ben", "Cat"])
    {'Ann': 334, 'Ben': 333, 'Cat': 333}

    >>> split_bill(900, ["Ann", "Ben"], {"Ann": 2, "Ben": 1})
    {'Ann': 600, 'Ben': 300}

    >>> split_bill(1000, ["Ann", "Ben"], tip_percent=12.5)
    {'Ann': 563, 'Ben': 562}

The tip is tip_percent of the total, rounded half up to the penny, and added
on. The resulting amount is divided by weight (default weight 1 for everyone).
Each share is first rounded down. Leftover pennies are then handed out one at
a time, to the people with the highest weights first, with ties broken by
position in `people`. Shares always sum exactly to total + tip.

All arithmetic uses fractions.Fraction, so floating-point error never changes
a penny result.
"""

import math
from fractions import Fraction


def _to_fraction(value, label):
    """Convert a numeric input to an exact Fraction.

    Floats are converted through their shortest decimal string, so that
    0.3 means exactly 3/10 rather than its binary approximation.
    """
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number, not bool")
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, Fraction):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{label} must be finite")
        return Fraction(str(value))
    raise ValueError(f"{label} must be a number")


def _tip_pence(total, tip_percent):
    """Tip in whole pence: tip_percent% of total, rounded half up."""
    exact_tip = Fraction(total) * tip_percent / 100
    return math.floor(exact_tip + Fraction(1, 2))


def _effective_weights(people, weights):
    """Map each person to an exact, validated, non-negative weight."""
    if not weights:
        return {name: Fraction(1) for name in people}

    for key in weights:
        if key not in people:
            raise ValueError(f"weight given for unknown person: {key!r}")

    effective = {}
    for name in people:
        if name in weights:
            weight = _to_fraction(weights[name], f"weight for {name!r}")
            if weight < 0:
                raise ValueError(f"weight for {name!r} must not be negative")
            effective[name] = weight
        else:
            effective[name] = Fraction(1)
    return effective


def _validate(total, people, weights, tip_percent):
    """Run every input check, in the fixed order from the plan.

    Returns the exact tip percentage and the effective weights.
    Raises ValueError on the first failed check, before any arithmetic.
    """
    if not isinstance(people, list):
        raise ValueError("people must be a list of names")
    if len(people) == 0:
        raise ValueError("people must not be empty")
    if len(set(people)) != len(people):
        raise ValueError("people names must be unique")

    if isinstance(total, bool) or not isinstance(total, int):
        raise ValueError("total must be an integer number of pence")
    if total < 0:
        raise ValueError("total must not be negative")

    tip_pct = _to_fraction(tip_percent, "tip_percent")
    if tip_pct < 0:
        raise ValueError("tip_percent must not be negative")

    if weights is not None and not isinstance(weights, dict):
        raise ValueError("weights must be a dict or None")

    effective = _effective_weights(people, weights)

    if sum(effective.values()) == 0:
        raise ValueError("at least one person must have a positive weight")

    return tip_pct, effective


def split_bill(total: int, people: list[str], weights: dict | None = None, tip_percent: float = 0) -> dict:
    """Split a bill of `total` pence, plus a tip, among `people`.

    Args:
        total: Bill total in pence, zero or more.
        people: Unique names, in the order used for tie-breaking.
        weights: Optional mapping of name to weight. A weight of 2 pays
            double a weight-1 share, and a weight of 0 pays nothing.
            People missing from the mapping have weight 1.
        tip_percent: Tip as a percentage of total, zero or more. The tip
            is rounded half up to the penny.

    Returns:
        A dict mapping each name to its share in whole pence, with keys in
        the order of `people`. The shares sum exactly to total + tip.

    Raises:
        ValueError: If people is empty or has duplicate names, total or
            tip_percent is negative or non-finite, a weight is negative,
            non-finite, or non-numeric, a weight key is not in people, or
            every effective weight is zero.
    """
    tip_pct, effective = _validate(total, people, weights, tip_percent)

    tip = _tip_pence(total, tip_pct)
    amount = total + tip

    weight_sum = sum(effective.values())

    shares = {}
    for name in people:
        exact = effective[name] * amount / weight_sum
        shares[name] = exact.numerator // exact.denominator

    leftover = amount - sum(shares.values())

    # Only positive-weight people may receive leftover pennies. Ordering is
    # by weight (highest first), then by position in people.
    candidates = sorted(
        (i for i, name in enumerate(people) if effective[name] > 0),
        key=lambda i: (-effective[people[i]], i),
    )
    for i in candidates[:leftover]:
        shares[people[i]] += 1

    return {name: shares[name] for name in people}
