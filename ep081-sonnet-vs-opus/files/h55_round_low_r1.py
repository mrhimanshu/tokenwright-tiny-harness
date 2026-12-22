import math


def round_to(x: float, n: int) -> float:
    """
    Return exactly what Python 3.11's round(x, n) returns for finite float x
    and integer n in [-20, 20], bit for bit (including the sign of zero).

    Method (all exact integer arithmetic):
      1. Write |x| = p / q exactly (q is a power of two).
      2. Scale by 10**n exactly: y = num / den.
      3. Round y to an integer k with ties-to-even.
      4. The decimal result is k * 10**(-n). Convert it to the nearest float:
         - n >= 0: k / 10**n  (int/int true division is correctly rounded)
         - n <  0: float(k * 10**(-n))  (int->float conversion is correctly rounded)
      5. Reapply the sign of x. A zero result takes the sign of x, as Python does.
    """
    x = float(x)
    n = int(n)

    negative = math.copysign(1.0, x) < 0.0
    p, q = abs(x).as_integer_ratio()

    if n >= 0:
        num = p * 10 ** n
        den = q
    else:
        num = p
        den = q * 10 ** (-n)

    # Round num/den to nearest integer, ties to even (num >= 0).
    k, r = divmod(num, den)
    twice = 2 * r
    if twice > den or (twice == den and (k & 1)):
        k += 1

    if k == 0:
        return -0.0 if negative else 0.0

    if n >= 0:
        value = k / (10 ** n)
    else:
        value = float(k * 10 ** (-n))

    return -value if negative else value
