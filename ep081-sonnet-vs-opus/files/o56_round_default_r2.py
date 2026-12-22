import math


def round_to(x: float, n: int) -> float:
    x = float(x)
    if not math.isfinite(x):
        return x

    p, q = abs(x).as_integer_ratio()

    # Scale so that we round num/den to the nearest integer.
    if n >= 0:
        scale = 10 ** n
        num, den = p * scale, q
    else:
        scale = 10 ** (-n)
        num, den = p, q * scale

    m, r = divmod(num, den)
    twice = 2 * r
    if twice > den or (twice == den and m & 1):
        m += 1

    # int / int true division is correctly rounded (half-even);
    # int -> float conversion is as well.
    if n >= 0:
        result = m / scale
    else:
        result = float(m * scale)

    return math.copysign(result, x)
