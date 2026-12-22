import math


def round_to(x: float, n: int) -> float:
    """Replicate Python 3.11's round(x, n) for finite floats.

    Round the exact binary value of x to n decimal places (ties go to the
    even digit), then return the float nearest to that decimal value.
    The sign of x is kept, so a zero result can be -0.0.
    """
    x = float(x)
    n = int(n)
    if math.isnan(x) or math.isinf(x) or x == 0.0:
        return x

    # Exact rational value of |x|.
    num, den = abs(x).as_integer_ratio()

    # Scale so the digits to keep become the integer part.
    if n >= 0:
        N = num * 10 ** n
        D = den
    else:
        N = num
        D = den * 10 ** (-n)

    # Round N/D to an integer, ties to even.
    q, r = divmod(N, D)
    twice = 2 * r
    if twice > D or (twice == D and (q & 1)):
        q += 1

    # Convert the decimal result q * 10**(-n) to the nearest float.
    # Both conversions below are correctly rounded.
    if q == 0:
        result = 0.0
    elif n >= 0:
        result = q / (10 ** n)  # int / int true division
    else:
        result = float(q * 10 ** (-n))

    return math.copysign(result, x)
