"""Exact reimplementation of round(x, n) for finite floats, using integers only."""

import math


def round_to(x: float, n: int) -> float:
    """Return the same float as Python 3.11's round(x, n).

    x must be a finite float. The exact binary value of x is rounded to n
    decimal places (ties to even), then converted to the nearest float.
    Raises OverflowError if the rounded value is too large for a float.
    """
    num, den = x.as_integer_ratio()
    num = abs(num)

    if n >= 0:
        scale = 10 ** n
        num *= scale
    else:
        scale = 10 ** -n
        den *= scale

    quotient, remainder = divmod(num, den)
    twice = 2 * remainder
    if twice > den or (twice == den and quotient & 1):
        quotient += 1

    # Both int / int and float(int) are correctly rounded.
    if n >= 0:
        magnitude = quotient / scale
    else:
        magnitude = float(quotient * scale)

    # copysign preserves the sign of x, including for zero results and -0.0.
    return math.copysign(magnitude, x)
