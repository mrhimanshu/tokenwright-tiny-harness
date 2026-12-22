import math


def _round_half_even(num: int, den: int) -> int:
    """Return num/den (den > 0, num >= 0) rounded to nearest integer, ties to even."""
    q, r = divmod(num, den)
    twice = 2 * r
    if twice > den or (twice == den and (q & 1)):
        q += 1
    return q


def round_to(x: float, n: int) -> float:
    """
    Bit-for-bit equivalent of Python 3.11's round(x, n) for finite float x
    and integer n in [-20, 20].

    The exact binary value of x (a rational p/q with q a power of two) is
    rounded to n decimal places with ties to even, using integer arithmetic.
    The resulting decimal value is then converted to the nearest float
    (correctly rounded). The sign is applied afterwards, so a zero result
    keeps the sign of x, as CPython does.
    """
    x = float(x)
    if not math.isfinite(x):
        return x  # CPython's round returns inf/nan unchanged
    n = int(n)

    sign = math.copysign(1.0, x)
    p, q = abs(x).as_integer_ratio()  # abs(x) = p / q exactly

    if n >= 0:
        # N = round_half_even(|x| * 10^n); result = N / 10^n
        # int / int true division is correctly rounded in CPython.
        scale = 10 ** n
        N = _round_half_even(p * scale, q)
        res = N / scale
    else:
        # N = round_half_even(|x| / 10^k), k = -n; result = N * 10^k
        # int -> float conversion is correctly rounded (raises OverflowError
        # if the value is too large, as CPython's round does).
        k = -n
        scale = 10 ** k
        N = _round_half_even(p, q * scale)
        res = float(N * scale)

    return math.copysign(res, sign)
