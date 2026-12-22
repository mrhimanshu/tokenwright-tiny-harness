import math


def round_to(x: float, n: int) -> float:
    """Return the same float as Python's round(x, n) for finite x."""
    num, den = abs(x).as_integer_ratio()
    scale = 10 ** abs(n)

    if n >= 0:
        num *= scale
    else:
        den *= scale

    # Exact round-half-even of num / den to an integer.
    q, r = divmod(num, den)
    twice = 2 * r
    if twice > den or (twice == den and q & 1):
        q += 1

    # Both conversions below are correctly rounded by Python.
    if n >= 0:
        result = q / scale
    else:
        result = float(q * scale)

    return math.copysign(result, x)
