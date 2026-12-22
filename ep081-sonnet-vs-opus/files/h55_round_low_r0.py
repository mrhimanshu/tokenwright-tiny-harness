import math


def round_to(x: float, n: int) -> float:
    """
    Return the same float as Python 3.11's round(x, n) for finite x and
    integer n in [-20, 20], bit for bit (including the sign of a zero result).

    Method: take the exact rational value of |x| = p/q (q is a power of two),
    scale by 10**n exactly, round to an integer with ties to even, then convert
    the resulting integer back to the nearest float. Integer true division and
    float(int) in CPython are both correctly rounded, so the final conversion
    yields the nearest double to the decimal result.
    """
    x = float(x)
    n = int(n)

    if x == 0.0:
        # Preserve the sign of a zero input.
        return x

    negative = x < 0.0
    a = -x if negative else x

    # Exact rational representation a = p / q.
    p, q = a.as_integer_ratio()

    # Scale: value * 10**n = num / den exactly.
    if n >= 0:
        num = p * 10 ** n
        den = q
    else:
        num = p
        den = q * 10 ** (-n)

    # Round num/den to nearest integer, ties to even.
    k, r = divmod(num, den)
    twice_r = 2 * r
    if twice_r > den or (twice_r == den and (k & 1)):
        k += 1

    # Convert the decimal result k * 10**(-n) to the nearest float.
    if n >= 0:
        res = k / (10 ** n)          # int / int: correctly rounded
    else:
        res = float(k * 10 ** (-n))  # int -> float: correctly rounded

    if negative:
        res = -res
    return res
