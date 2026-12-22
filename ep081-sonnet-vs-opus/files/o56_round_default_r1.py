import math


def round_to(x: float, n: int) -> float:
    x = float(x)
    if x == 0.0 or not math.isfinite(x):
        return x

    # Exact value of |x| as a ratio of integers.
    p, q = abs(x).as_integer_ratio()

    # Scale so that the target decimal position is the units digit.
    if n >= 0:
        scale = 10 ** n
        p *= scale
    else:
        scale = 10 ** (-n)
        q *= scale

    # Round p/q to the nearest integer, ties to even.
    m, r = divmod(p, q)
    twice = 2 * r
    if twice > q or (twice == q and m & 1):
        m += 1

    # Convert back; both operations are correctly rounded (half-even).
    if n >= 0:
        result = m / scale
    else:
        result = float(m * scale)

    return math.copysign(result, x)
