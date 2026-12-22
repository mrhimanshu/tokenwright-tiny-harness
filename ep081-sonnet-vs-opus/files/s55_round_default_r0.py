import math


def round_to(x: float, n: int) -> float:
    if x != x or x in (math.inf, -math.inf) or x == 0:
        return x
    neg = math.copysign(1.0, x) < 0
    num, den = abs(x).as_integer_ratio()
    if n >= 0:
        num *= 10 ** n
    else:
        den *= 10 ** (-n)
    q, r = divmod(num, den)
    twice = 2 * r
    if twice > den or (twice == den and (q & 1)):
        q += 1
    # result is q * 10**(-n), correctly rounded to nearest float
    if q == 0:
        res = 0.0
    elif n >= 0:
        res = q / (10 ** n)          # int/int true division is correctly rounded
    else:
        res = float(q * 10 ** (-n))  # raises OverflowError if too large, like CPython
    return -res if neg else res
