import math


def round_to(x: float, n: int) -> float:
    """Return exactly what Python 3.11's round(x, n) returns for finite float x.

    Method:
      * Write |x| = p / q exactly (q is a power of two).
      * Compute N = round-half-even(|x| * 10**n) using only integer arithmetic.
      * Convert the decimal value N * 10**(-n) to the nearest double. CPython's
        int/int true division and int->float conversion are both correctly
        rounded (round-half-even), so this matches the nearest-double step of
        Python's round().
      * Restore the sign of x, including -0.0 for negative inputs that round to zero.
    """
    x = float(x)
    n = int(n)
    if x == 0.0:
        # round(-0.0, n) == -0.0 and round(0.0, n) == 0.0
        return x

    p, q = abs(x).as_integer_ratio()

    if n >= 0:
        # |x| * 10**n = (p * 10**n) / q
        a = p * 10 ** n
        b = q
    else:
        # |x| * 10**n = p / (q * 10**(-n))
        a = p
        b = q * 10 ** (-n)

    # Round-half-even of a / b (a, b > 0)
    N, r = divmod(a, b)
    twice_r = 2 * r
    if twice_r > b or (twice_r == b and (N & 1)):
        N += 1

    # Nearest double to the exact decimal value N * 10**n
    if n >= 0:
        # Correctly rounded integer true division (CPython long_true_divide)
        res = N / (10 ** n)
    else:
        # Correctly rounded int -> float conversion
        res = float(N * (10 ** (-n)))

    # Apply the sign of x (also yields -0.0 for negative values rounding to zero)
    return math.copysign(res, x)
