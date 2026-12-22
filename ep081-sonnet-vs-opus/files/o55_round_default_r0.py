import math


def round_to(x: float, n: int) -> float:
    """Replicate Python 3.11's round(x, n) for finite floats and integer n.

    The exact binary value of x is rounded to n decimal places (ties go to
    the even digit). The result is the float nearest to that decimal value,
    carrying the sign of x (so a zero result keeps x's sign).
    """
    x = float(x)
    n = int(n)

    # Handle non-finite inputs the same way CPython does.
    if math.isnan(x) or math.isinf(x):
        return x

    # Exact rational value of x. The denominator is a power of two.
    m, d = x.as_integer_ratio()
    am = abs(m)

    # Compute |x| * 10**n exactly as the fraction num / den.
    if n >= 0:
        num = am * (10 ** n)
        den = d
    else:
        num = am
        den = d * (10 ** (-n))

    # Round num / den to an integer k, ties to even.
    k, r = divmod(num, den)
    twice_r = 2 * r
    if twice_r > den or (twice_r == den and (k & 1)):
        k += 1

    # Convert k * 10**(-n) to the nearest float.
    # Python's int / int true division and float(int) are correctly rounded.
    if n >= 0:
        result = k / (10 ** n)
    else:
        result = float(k * (10 ** (-n)))

    # Python always gives the result the sign of x, including signed zeros.
    return math.copysign(result, x)
