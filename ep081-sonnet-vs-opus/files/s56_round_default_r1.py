import math


def round_to(x: float, n: int) -> float:
    """Return the same float as round(x, n) for finite x and -20 <= n <= 20."""
    num, den = abs(x).as_integer_ratio()

    # Express |x| * 10**n exactly as num / den.
    if n >= 0:
        num *= 10 ** n
    else:
        den *= 10 ** -n

    # Round to the nearest integer, ties to even.
    q, r = divmod(num, den)
    twice = 2 * r
    if twice > den or (twice == den and q & 1):
        q += 1

    # int / int true division is correctly rounded, and raises
    # OverflowError if the result does not fit in a float.
    if n >= 0:
        result = q / 10 ** n
    else:
        result = (q * 10 ** -n) / 1

    # Preserve the sign of x, including for zero results.
    return math.copysign(result, x)
