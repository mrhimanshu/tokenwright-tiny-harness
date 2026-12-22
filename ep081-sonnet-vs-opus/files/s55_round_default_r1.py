import math


def round_to(x: float, n: int) -> float:
    if x != x or x in (math.inf, -math.inf) or x == 0.0:
        return x
    neg = math.copysign(1.0, x) < 0
    num, den = abs(x).as_integer_ratio()
    if n >= 0:
        num *= 10 ** n
    else:
        den *= 10 ** (-n)
    q, r = divmod(num, den)
    r2 = 2 * r
    if r2 > den or (r2 == den and (q & 1)):
        q += 1
    if n >= 0:
        res = q / (10 ** n)      # correctly rounded int/int true division
    else:
        res = float(q * 10 ** (-n))  # correctly rounded int -> float
    return -res if neg else res
