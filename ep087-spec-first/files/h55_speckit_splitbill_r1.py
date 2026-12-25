"""Dinner bill splitter.

Splits a bill, given in pence, among diners. A tip is added first, then the
grand total is divided by weight using exact rational arithmetic. Each person
first receives the floor of their exact share. Leftover pennies are then handed
out one at a time, biggest weight first, with ties broken by position in
``people``. The shares always sum exactly to ``total + tip``.

Standard library only (Python 3.11+).
"""

from __future__ import annotations

import math
import numbers
from decimal import Decimal
from fractions import Fraction
from typing import Any, Mapping

__all__ = ["split_bill"]


def _to_exact(value: Any, label: str) -> Fraction:
    """Convert a number to an exact Fraction, read as written.

    Floats are converted through their shortest round-trip decimal string, so
    ``12.5`` becomes exactly ``25/2`` and ``0.1`` becomes exactly ``1/10``.

    Raises:
        ValueError: for booleans, NaN, or infinite values.
        TypeError: for values that are not real numbers.
    """
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a number, not a bool")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(f"{label} must be finite")
        return Fraction(value)
    if isinstance(value, Fraction):
        return value
    if isinstance(value, numbers.Integral):
        return Fraction(int(value))
    if isinstance(value, numbers.Real):
        as_float = float(value)
        if not math.isfinite(as_float):
            raise ValueError(f"{label} must be finite")
        return Fraction(Decimal(repr(as_float)))
    raise TypeError(f"{label} must be a real number, not {type(value).__name__}")


def split_bill(
    total: int,
    people: list[str],
    weights: dict | None = None,
    tip_percent: float = 0,
) -> dict:
    """Split a bill in pence among diners, including a tip.

    Args:
        total: Bill subtotal in pence. Must be a non-negative integer.
        people: Unique diner names. Must be non-empty. Order matters: it is the
            tie-breaker for leftover pennies and the order of the result.
        weights: Optional mapping of name to non-negative weight. A person not
            in a non-empty mapping has weight 1. A weight of 0 pays nothing.
            Names that are not in ``people`` are an error.
        tip_percent: Tip as a percentage of ``total``, non-negative and finite.
            The tip is rounded half up to the penny and added to the total
            before splitting.

    Returns:
        A dict mapping each name in ``people`` to a non-negative integer number
        of pence. The values sum exactly to ``total + tip``.

    Raises:
        ValueError: if ``people`` is empty or has duplicate names, ``total`` or
            ``tip_percent`` is negative or not finite, ``weights`` names someone
            not in ``people``, any weight is negative, NaN, infinite, or a bool,
            or every effective weight is zero.
        TypeError: if an argument has the wrong type.
    """
    # 1. People must be a non-empty list of unique names.
    if isinstance(people, str) or not isinstance(people, (list, tuple)):
        raise TypeError("people must be a list of names")
    names = list(people)
    if not names:
        raise ValueError("people must not be empty")
    if len(set(names)) != len(names):
        raise ValueError("people names must be unique")

    # 2. Total must be a non-negative integer number of pence.
    if isinstance(total, bool) or not isinstance(total, numbers.Integral):
        raise TypeError("total must be an integer number of pence")
    total = int(total)
    if total < 0:
        raise ValueError("total must not be negative")

    # 3. Tip percentage must be finite and non-negative.
    tip_rate = _to_exact(tip_percent, "tip_percent")
    if tip_rate < 0:
        raise ValueError("tip_percent must not be negative")

    # 4. Weights: names must exist in people, values must be valid.
    if weights is None:
        weights = {}
    if not isinstance(weights, Mapping):
        raise TypeError("weights must be a mapping of name to number, or None")

    name_set = set(names)
    for key in weights:
        if key not in name_set:
            raise ValueError(f"weights names {key!r}, which is not in people")

    effective: list[Fraction] = []
    for name in names:
        if name in weights:
            value = _to_exact(weights[name], f"weight for {name!r}")
            if value < 0:
                raise ValueError(f"weight for {name!r} must not be negative")
        else:
            value = Fraction(1)
        effective.append(value)

    if sum(effective, Fraction(0)) == 0:
        raise ValueError("at least one person must have a positive weight")

    # 5. Tip is tip_percent of the total, rounded half up to the penny.
    tip = math.floor(Fraction(total) * tip_rate / 100 + Fraction(1, 2))
    grand = total + tip

    # 6. Each person gets the floor of their exact proportional share.
    weight_sum = sum(effective, Fraction(0))
    amounts = [
        math.floor(Fraction(grand) * w / weight_sum) for w in effective
    ]

    # 7. Hand out leftover pennies one at a time: biggest weight first, then
    #    earlier position in people. Zero-weight people are never eligible.
    leftover = grand - sum(amounts)
    eligible = sorted(
        (i for i, w in enumerate(effective) if w > 0),
        key=lambda i: (-effective[i], i),
    )
    if leftover < 0 or leftover > len(eligible):
        # Cannot happen: fractional parts sum to an integer below the number
        # of positive-weight people. Guard against a logic error.
        raise RuntimeError("internal error: leftover out of range")
    for i in eligible[:leftover]:
        amounts[i] += 1

    # 8. Return in people order.
    return {name: amounts[i] for i, name in enumerate(names)}
