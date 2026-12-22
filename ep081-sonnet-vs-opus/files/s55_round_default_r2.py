import math


def round_to(x: float, n: int) -> float:
    if x == 0.0 or math.isnan(x) or math.isinf(x):
        return x
    neg = x < 0
    p, q = abs(x).as_integer_ratio()
    if n >= 0:
        scale = 10 ** n
        num, den = p * scale, q
    else:
        scale = 10 ** (-n)
        num, den = p, q * scale
    r, rem = divmod(num, den)
    twice = 2 * rem
    if twice > den or (twice == den and (r & 1)):
        r += 1
    if r == 0:
        return -0.0 if neg else 0.0
    if n >= 0:
        res = r / (10 ** n)          # correctly rounded int true division
    else:
        res = float(r * (10 ** (-n)))  # correctly rounded int -> float
    return -res if neg else res
