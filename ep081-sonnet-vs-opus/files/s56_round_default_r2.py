"""Exact reimplementation of round(x, n) for finite floats."""

import math


def round_to(x: float, n: int) -> float:
    """Return the same float as Python 3.11's round(x, n).

    x must be a finite float and n an integer (intended range -20..20).
    Raises OverflowError if the rounded value is too large for a float.
    """
    numerator, denominator = abs(x).as_integer_ratio()

    # Express |x| * 10**n as the exact fraction numerator / denominator.
    if n >= 0:
        numerator *= 10 ** n
    else:
        denominator *= 10 ** -n

    # Round to the nearest integer, ties to even.
    quotient, remainder = divmod(numerator, denominator)
    twice = 2 * remainder
    if twice > denominator or (twice == denominator and quotient & 1):
        quotient += 1

    # Both int / int and float(int) are correctly rounded in CPython.
    if n >= 0:
        magnitude = quotient / 10 ** n
    else:
        magnitude = float(quotient * 10 ** -n)

    # copysign keeps the sign of x, including for zero results.
    return math.copysign(magnitude, x)
