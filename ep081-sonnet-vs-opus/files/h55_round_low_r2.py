import math


def round_to(x: float, n: int) -> float:
    """
    Return exactly the same float as Python 3.11's round(x, n) for finite x
    and integer n in [-20, 20].

    The exact binary value of |x| is rounded to n decimal places with ties
    going to the even digit, and the result is converted to the nearest float.
    The sign is restored afterwards, so a zero result keeps the sign of x.
    """
    x = float(x)
    negative = math.copysign(1.0, x) < 0.0
    p, q = abs(x).as_integer_ratio()  # |x| = p / q exactly, q is a power of 2

    if n >= 0:
        scale = 10 ** n
        num = p * scale
        den = q
        # Round num/den to the nearest integer, ties to even.
        qq, r = divmod(num, den)
        twice = 2 * r
        if twice > den or (twice == den and (qq & 1)):
            qq += 1
        # Correctly rounded integer division: qq / 10**n is the nearest float
        # to the decimal result qq * 10**-n.
        result = qq / scale
    else:
        scale = 10 ** (-n)
        num = p
        den = q * scale
        # Round num/den to the nearest integer, ties to even.
        qq, r = divmod(num, den)
        twice = 2 * r
        if twice > den or (twice == den and (qq & 1)):
            qq += 1
        # Integer-to-float conversion is correctly rounded; overflow raises
        # OverflowError, as Python's round does.
        result = float(qq * scale)

    return -result if negative else result
