import math


def round_to(x: float, n: int) -> float:
    """Return exactly what Python 3.11's round(x, n) returns for a float x and int n.

    The exact binary value of x is scaled by 10**n, rounded to the nearest
    integer with ties going to the even integer, and the resulting decimal
    value is converted to the nearest float (correctly rounded). The sign of
    the result is the sign of x, so zero results keep their sign.
    """
    x = float(x)
    n = int(n)

    # Non-finite values are returned unchanged, as Python does.
    if math.isnan(x) or math.isinf(x):
        return x

    # Work with the magnitude; the sign is restored at the end.
    p, q = abs(x).as_integer_ratio()  # exact: |x| = p / q, q a power of two

    # |x| * 10**n = N / D exactly.
    if n >= 0:
        N = p * (10 ** n)
        D = q
    else:
        N = p
        D = q * (10 ** (-n))

    # Round N/D to nearest integer, ties to even.
    k, r = divmod(N, D)
    twice_r = 2 * r
    if twice_r > D or (twice_r == D and (k & 1)):
        k += 1

    # Convert the decimal value k * 10**(-n) to the nearest float.
    if n >= 0:
        # int / int true division in CPython is correctly rounded.
        mag = k / (10 ** n)
    else:
        try:
            # int -> float conversion is correctly rounded (half-even).
            mag = float(k * (10 ** (-n)))
        except OverflowError:
            mag = math.inf

    # Apply the sign of x (including negative zero results).
    return math.copysign(mag, x)
