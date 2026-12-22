"""Exact reimplementation of round(x, n) for finite floats."""

import math


def round_to(x: float, n: int) -> float:
    """Return the same float as round(x, n) for finite x and -20 <= n <= 20.

    The exact binary value of x is rounded to n decimal places (ties to even),
    and the float nearest to that decimal value is returned.

    Raises OverflowError if the rounded value is too large for a float.
    """
    # Exact value of |x| as num / den.
    num, den = abs(x).as_integer_ratio()

    # Express |x| * 10**n as an exact fraction.
    if n >= 0:
        num *= 10 ** n
    else:
        den *= 10 ** -n

    # Round to the nearest integer, ties to even.
    quotient, remainder = divmod(num, den)
    twice = 2 * remainder
    if twice > den or (twice == den and quotient & 1):
        quotient += 1

    # Convert quotient * 10**-n to the nearest float.
    # Integer true division and int-to-float conversion are correctly rounded.
    if n >= 0:
        magnitude = quotient / 10 ** n
    else:
        magnitude = float(quotient * 10 ** -n)

    # Keep the sign of x, including for zero results.
    return math.copysign(magnitude, x)
