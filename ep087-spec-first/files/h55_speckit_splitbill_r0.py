"""Split a restaurant bill (in pence) among named diners, with an optional tip.

Standard library only. All penny arithmetic uses exact rational numbers
(fractions.Fraction), so no binary floating-point error can change a result.
"""

import math
from fractions import Fraction
from typing import Dict, List, Optional, Union

Number = Union[int, float, Fraction]


def _to_fraction(value: Number, field: str) -> Fraction:
    """Convert a numeric input to an exact Fraction.

    Floats are converted through their shortest repr, so 0.1 means exactly
    one tenth rather than its binary approximation. Non-finite floats are
    rejected before conversion.

    Raises:
        ValueError: if a float is NaN or infinite.
        TypeError: if the value is not an int, float, or Fraction.
    """
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"{field} must be a finite number, got {value!r}")
        return Fraction(repr(value))
    raise TypeError(
        f"{field} must be an int, float or Fraction, got {type(value).__name__}"
    )


def _round_half_up(value: Fraction) -> int:
    """Round a non-negative exact value to the nearest integer, half up.

    Uses floor(value + 1/2) rather than the built-in round(), which applies
    banker's rounding and would send 100.5 to 100.
    """
    return math.floor(value + Fraction(1, 2))


def split_bill(
    total: int,
    people: List[str],
    weights: Optional[Dict[str, Number]] = None,
    tip_percent: float = 0,
) -> Dict[str, int]:
    """Divide a bill, including a percentage tip, among diners.

    Args:
        total: Bill total before tip, in pence. Must be a non-negative int.
        people: Unique diner names. Leftover pennies are handed out in this
            order when weights are equal.
        weights: Optional mapping of name to share weight. A missing name
            has weight 1, and weight 0 means the person pays nothing. Keys
            that are not in ``people`` are rejected. ``None`` or ``{}`` means
            everyone pays the same.
        tip_percent: Tip as a percentage of total. Must be finite and
            non-negative. The tip is rounded half up to the penny and added
            to the total.

    Returns:
        A dict mapping each name in ``people`` (in the same order) to an
        int number of pence. The values sum exactly to ``total + tip``.

    Allocation rule:
        Each person first receives the floor of their exact share of
        ``total + tip``. The remaining pennies are then handed out one at a
        time to people with positive weight, largest weight first. Equal
        weights are ordered by their position in ``people``.

    Raises:
        ValueError: if ``people`` is empty, names are not unique, ``total``
            or ``tip_percent`` is negative or non-finite, a weight is
            negative or non-finite, ``weights`` names someone not in
            ``people``, or every effective weight is zero.
        TypeError: if ``total`` is not an int, or a numeric argument has an
            unsupported type.
    """
    names = list(people)

    # 1. People must be non-empty with unique names.
    if not names:
        raise ValueError("people must contain at least one name")
    if len(set(names)) != len(names):
        seen = set()
        duplicates = []
        for name in names:
            if name in seen and name not in duplicates:
                duplicates.append(name)
            seen.add(name)
        raise ValueError(f"people names must be unique; duplicated: {duplicates!r}")

    # 2. Total must be a non-negative int number of pence.
    if isinstance(total, bool) or not isinstance(total, int):
        raise TypeError(f"total must be an int number of pence, got {type(total).__name__}")
    if total < 0:
        raise ValueError(f"total must be non-negative, got {total}")

    # 3. Tip percentage must be finite and non-negative.
    tip_rate = _to_fraction(tip_percent, "tip_percent")
    if tip_rate < 0:
        raise ValueError(f"tip_percent must be non-negative, got {tip_percent!r}")

    # 4. Weights: no unknown names, each finite and non-negative.
    if weights is None:
        weights = {}
    known = set(names)
    unknown = [key for key in weights if key not in known]
    if unknown:
        raise ValueError(f"weights name people not in people: {unknown!r}")

    effective: List[Fraction] = []
    for name in names:
        if name in weights:
            weight = _to_fraction(weights[name], f"weight for {name!r}")
            if weight < 0:
                raise ValueError(f"weight for {name!r} must be non-negative, got {weights[name]!r}")
        else:
            weight = Fraction(1)
        effective.append(weight)

    # 5. At least one person must have a positive weight.
    weight_sum = sum(effective, Fraction(0))
    if weight_sum == 0:
        raise ValueError("every weight is zero, so nobody would pay")

    # Tip, then the amount to distribute.
    tip = _round_half_up(Fraction(total) * tip_rate / 100)
    amount = total + tip

    # Base shares: floor of the exact share.
    shares = [math.floor(amount * weight / weight_sum) for weight in effective]

    # Leftover pennies, one at a time: largest weight first, then people order.
    leftover = amount - sum(shares)
    candidates = sorted(
        (i for i in range(len(names)) if effective[i] > 0),
        key=lambda i: (-effective[i], i),
    )
    for i in candidates[:leftover]:
        shares[i] += 1

    return {names[i]: shares[i] for i in range(len(names))}
