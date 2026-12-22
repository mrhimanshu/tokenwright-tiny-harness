"""Exact reimplementation of round(x, n) for finite floats."""

import math


def _div_half_even(num: int, den: int) -> int:
    """Return num / den rounded to the nearest integer, ties to even.

    Requires num >= 0 and den > 0.
    """
    quotient, remainder = divmod(num, den)
    twice = 2 * remainder
    if twice > den or (twice == den and quotient & 1):
        quotient += 1
    return quotient


def round_to(x: float, n: int) -> float:
    """Return the same float as Python's round(x, n) for finite x."""
    num, den = abs(x).as_integer_ratio()

    if n >= 0:
        scale = 10 ** n
        digits = _div_half_even(num * scale, den)
        # int / int true division is correctly rounded.
        magnitude = digits / scale
    else:
        scale = 10 ** (-n)
        digits = _div_half_even(num, den * scale)
        # int -> float conversion is correctly rounded (half to even).
        magnitude = float(digits * scale)

    return math.copysign(magnitude, x)
