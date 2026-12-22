import math


def round_to(x: float, n: int) -> float:
    """Return exactly the same float as Python 3.11's round(x, n) for finite x."""
    x = float(x)
    if math.isnan(x) or math.isinf(x):
        return x
    if x == 0.0:
        return x  # preserves sign of zero
    p, q = x.as_integer_ratio()
    a = abs(p)

    if n >= 0:
        num = a * (10 ** n)
        den = q
    else:
        num = a
        den = q * (10 ** (-n))

    m, r = divmod(num, den)
    twice = 2 * r
    if twice > den or (twice == den and (m & 1)):
        m += 1

    if m == 0:
        return math.copysign(0.0, x)

    if n >= 0:
        try:
            val = m / (10 ** n)  # int true division is correctly rounded
        except OverflowError:
            raise OverflowError("rounded value too large to represent")
    else:
        try:
            val = float(m * (10 ** (-n)))  # correctly rounded int->float
        except OverflowError:
            raise OverflowError("rounded value too large to represent")

    if math.isinf(val):
        raise OverflowError("rounded value too large to represent")
    return math.copysign(val, x)
