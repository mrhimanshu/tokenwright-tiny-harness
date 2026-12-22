"""Pure-Python re-implementation of format(float, spec) as in CPython 3.11."""

import math
import sys

_ALIGN = ("<", ">", "=", "^")
_INT_MAX = 2147483647


def _parse_int(spec, pos):
    value = 0
    start = pos
    while pos < len(spec) and spec[pos].isdecimal():
        value = value * 10 + int(spec[pos])
        if value > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (value if pos > start else None), pos


def _parse_spec(spec):
    fill = " "
    align = ">"
    sign = ""
    no_neg_0 = False
    alt = False
    sep = ""
    precision = None
    type_ = ""
    fill_specified = False
    align_specified = False
    pos = 0
    end = len(spec)

    def peek():
        return spec[pos] if pos < end else ""

    if end - pos >= 2 and spec[pos + 1] in _ALIGN:
        fill, align = spec[pos], spec[pos + 1]
        fill_specified = align_specified = True
        pos += 2
    elif end - pos >= 1 and spec[pos] in _ALIGN:
        align = spec[pos]
        align_specified = True
        pos += 1

    if peek() in ("+", "-", " "):
        sign = peek()
        pos += 1
    if peek() == "z":
        no_neg_0 = True
        pos += 1
    if peek() == "#":
        alt = True
        pos += 1
    if not fill_specified and peek() == "0":
        fill = "0"
        if not align_specified:
            align = "="
        pos += 1

    width, pos = _parse_int(spec, pos)

    if peek() == ",":
        sep = ","
        pos += 1
    if peek() == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if peek() == "," and sep == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    if peek() == ".":
        pos += 1
        precision, pos = _parse_int(spec, pos)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    if end - pos == 1:
        type_ = spec[pos]

    if type_ not in ("", "e", "E", "f", "F", "g", "G", "n", "%"):
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and type_ == "n":
        raise ValueError("Cannot specify a thousands separator with 'n'")
    if precision is not None and precision > _INT_MAX:
        raise ValueError("precision too big")

    return fill, align, sign, no_neg_0, alt, width, sep, precision, type_


def _div_half_even(num, den):
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and q & 1):
        q += 1
    return q


def _digits_shortest(x):
    """Digits and decimal point position of the shortest repr of x >= 0."""
    mantissa, _, exp = float.__repr__(x).partition("e")
    int_part, _, frac_part = mantissa.partition(".")
    digits = int_part + frac_part
    decpt = len(int_part) + (int(exp) if exp else 0)
    stripped = digits.lstrip("0")
    decpt -= len(digits) - len(stripped)
    stripped = stripped.rstrip("0")
    if not stripped:
        return "0", 1
    return stripped, decpt


def _digits_fixed(x, places):
    """Round x >= 0 to the given number of decimal places."""
    if x == 0:
        return "0", 1
    num, den = x.as_integer_ratio()
    # A double has at most 1074 fractional digits; the rest are zeros.
    p = min(places, 1100)
    q = _div_half_even(num * 10 ** p, den)
    if q == 0:
        return "", -places
    s = str(q)
    return s.rstrip("0"), len(s) - p


def _digits_significant(x, count):
    """Round x >= 0 to the given number of significant digits."""
    if x == 0:
        return "0", 1
    # A double has fewer than 800 significant digits.
    count = min(count, 800)
    num, den = x.as_integer_ratio()

    # Find k such that 10**k <= x < 10**(k+1).
    k = len(str(num)) - len(str(den))
    if k >= 0:
        if num < den * 10 ** k:
            k -= 1
    elif num * 10 ** -k < den:
        k -= 1

    scale = count - 1 - k
    if scale >= 0:
        q = _div_half_even(num * 10 ** scale, den)
    else:
        q = _div_half_even(num, den * 10 ** -scale)
    s = str(q)
    if len(s) > count:
        k += 1
    return s.rstrip("0"), k + 1


def _double_to_string(x, code, precision, alt, add_dot_0, no_neg_0):
    """Equivalent of PyOS_double_to_string. Returns (negative, body)."""
    upper = code in ("E", "F", "G")
    code = code.lower()
    negative = math.copysign(1.0, x) < 0

    if math.isnan(x):
        return False, "NAN" if upper else "nan"
    if math.isinf(x):
        return negative, "INF" if upper else "inf"

    x = abs(x)
    if code == "r":
        digits, decpt = _digits_shortest(x)
    elif code == "f":
        digits, decpt = _digits_fixed(x, precision)
    elif code == "e":
        precision += 1
        digits, decpt = _digits_significant(x, precision)
    else:
        precision = max(precision, 1)
        digits, decpt = _digits_significant(x, precision)

    if no_neg_0 and negative and digits in ("", "0"):
        negative = False

    use_exp = False
    end = len(digits)
    if code == "e":
        use_exp = True
        end = precision
    elif code == "f":
        end = decpt + precision
    elif code == "g":
        limit = precision - 1 if add_dot_0 else precision
        use_exp = decpt <= -4 or decpt > limit
        if alt:
            end = precision
    else:
        use_exp = decpt <= -4 or decpt > 16

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1

    start = decpt - 1 if decpt <= 0 else 0
    if not use_exp and add_dot_0:
        end = end if end > decpt else decpt + 1
    else:
        end = max(end, decpt)

    full = "0" * -start + digits + "0" * (end - len(digits))
    point = decpt - start
    body = full[:point] + "." + full[point:]
    if body.endswith(".") and not alt:
        body = body[:-1]

    if use_exp:
        exp_sign = "-" if exp < 0 else "+"
        body += ("E" if upper else "e") + exp_sign + str(abs(exp)).rjust(2, "0")

    return negative, body


def _group_digits(digits, min_width, sep):
    """Zero-pad and group the integer digits, as CPython does."""
    if not sep:
        return digits.rjust(min_width, "0")

    chunks = []  # built from right to left
    remaining = len(digits)
    while True:
        length = min(3, max(remaining, min_width, 1))
        zeros = max(0, length - remaining)
        chars = max(0, min(remaining, length))
        chunks.append("0" * zeros + digits[remaining - chars:remaining])
        remaining -= chars
        min_width -= length
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return sep.join(reversed(chunks))


def ffmt(x: float, spec: str) -> str:
    fill, align, sign, no_neg_0, alt, width, sep, precision, type_ = _parse_spec(spec)

    code = type_
    add_dot_0 = False
    percent = False
    default_precision = 6
    if code == "":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    elif code == "n":
        code = "g"
    elif code == "%":
        code = "f"
        x = x * 100
        percent = True

    if precision is None:
        precision = default_precision
    elif code == "r":
        code = "g"

    negative, body = _double_to_string(x, code, precision, alt, add_dot_0, no_neg_0)
    if percent:
        body += "%"

    # Split into leading integer digits and the remainder.
    n = 0
    while n < len(body) and body[n] in "0123456789":
        n += 1
    int_digits, rest = body[:n], body[n:]

    if negative:
        sign_str = "-"
    elif sign in ("+", " "):
        sign_str = sign
    else:
        sign_str = ""

    width = -1 if width is None else width
    non_digits = len(sign_str) + len(rest)
    if int_digits:
        min_width = width - non_digits if fill == "0" and align == "=" else 0
        int_digits = _group_digits(int_digits, max(min_width, 0), sep)

    padding = max(0, width - non_digits - len(int_digits))
    number = int_digits + rest

    if align == "<":
        return sign_str + number + fill * padding
    if align == "=":
        return sign_str + fill * padding + number
    if align == "^":
        left = padding // 2
        return fill * left + sign_str + number + fill * (padding - left)
    return fill * padding + sign_str + number
