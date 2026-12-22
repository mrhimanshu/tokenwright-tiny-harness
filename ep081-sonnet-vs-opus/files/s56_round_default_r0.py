import math


def _div_round_half_even(num: int, den: int) -> int:
    """Return num/den rounded to the nearest integer, ties to even.

    Requires num >= 0 and den > 0.
    """
    quotient, remainder = divmod(num, den)
    twice = 2 * remainder
    if twice > den or (twice == den and quotient & 1):
        quotient += 1
    return quotient


def round_to(x: float, n: int) -> float:
    """Return the same float as Python's round(x, n) for finite x."""
    # Exact binary value of |x| as p / q.
    p, q = abs(x).as_integer_ratio()

    if n >= 0:
        scale = 10 ** n
        m = _div_round_half_even(p * scale, q)
        # int / int true division is correctly rounded.
        magnitude = m / scale
    else:
        scale = 10 ** (-n)
        m = _div_round_half_even(p, q * scale)
        # int -> float conversion is correctly rounded and raises
        # OverflowError if the value is too large, as round() does.
        magnitude = float(m * scale)

    # Keep the sign of x, including for zero results and x == -0.0.
    return math.copysign(magnitude, x)
