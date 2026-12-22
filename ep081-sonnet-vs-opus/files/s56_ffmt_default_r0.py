"""Pure-Python re-implementation of format(float, spec) as in CPython 3.11."""

import math
import sys
import unicodedata

_INT_MAX = 2**31 - 1
_ALIGNS = ("<", ">", "=", "^")
# A double never has more than 1074 non-zero decimal places (or 767
# significant digits), so any digits requested beyond this are zeros.
_DIGIT_CAP = 1100


def _get_integer(spec, pos):
    value = 0
    start = pos
    while pos < len(spec):
        digit = unicodedata.decimal(spec[pos], None)
        if digit is None:
            break
        value = value * 10 + digit
        if value > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (value if pos > start else -1), pos


def _parse(spec):
    fill, align, sign = " ", ">", ""
    no_neg_0 = alternate = False
    fill_specified = align_specified = False
    pos = 0
    end = len(spec)

    if end - pos >= 2 and spec[pos + 1] in _ALIGNS:
        fill, align = spec[pos], spec[pos + 1]
        fill_specified = align_specified = True
        pos += 2
    elif end - pos >= 1 and spec[pos] in _ALIGNS:
        align = spec[pos]
        align_specified = True
        pos += 1

    if pos < end and spec[pos] in ("+", "-", " "):
        sign = spec[pos]
        pos += 1
    if pos < end and spec[pos] == "z":
        no_neg_0 = True
        pos += 1
    if pos < end and spec[pos] == "#":
        alternate = True
        pos += 1
    if not fill_specified and pos < end and spec[pos] == "0":
        fill = "0"
        if not align_specified:
            align = "="
        pos += 1

    width, pos = _get_integer(spec, pos)

    sep = ""
    if pos < end and spec[pos] == ",":
        sep = ","
        pos += 1
    if pos < end and spec[pos] == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if pos < end and spec[pos] == ",":
        if sep == "_":
            raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < end and spec[pos] == ".":
        pos += 1
        precision, pos = _get_integer(spec, pos)
        if precision < 0:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    type_ = spec[pos] if end - pos == 1 else ""

    if type_ not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and type_ == "n":
        raise ValueError("Cannot specify a thousands separator with 'n'.")
    if precision > _INT_MAX:
        raise ValueError("precision too big")

    return fill, align, sign, no_neg_0, alternate, width, sep, precision, type_


def _div_half_even(a, b):
    q, r = divmod(a, b)
    twice = 2 * r
    if twice > b or (twice == b and q & 1):
        q += 1
    return q


def _shortest_digits(x):
    text = repr(x)
    mantissa, _, exp = text.partition("e")
    int_part, _, frac = mantissa.partition(".")
    combined = int_part + frac
    stripped = combined.lstrip("0")
    if not stripped:
        return "0", 1
    decpt = len(int_part) + int(exp or 0) - (len(combined) - len(stripped))
    return stripped.rstrip("0"), decpt


def _fixed_digits(x, places):
    """Round x >= 0 to the given number of decimal places."""
    places = min(places, _DIGIT_CAP)
    num, den = x.as_integer_ratio()
    n = _div_half_even(num * 10**places, den)
    if n == 0:
        return "0", 1
    s = str(n)
    return s.rstrip("0"), len(s) - places


def _significant_digits(x, count):
    """Round x >= 0 to the given number of significant digits."""
    if x == 0:
        return "0", 1
    count = min(count, _DIGIT_CAP)
    num, den = x.as_integer_ratio()
    k = len(str(num)) - len(str(den))
    # Ensure 10**k <= num/den
    if (num < den * 10**k) if k >= 0 else (num * 10**-k < den):
        k -= 1
    shift = count - 1 - k
    if shift >= 0:
        n = _div_half_even(num * 10**shift, den)
    else:
        n = _div_half_even(num, den * 10**-shift)
    s = str(n)
    # A carry can add one digit; it is then a trailing zero.
    if len(s) > count:
        k += 1
    return s.rstrip("0"), k + 1


def _double_to_string(x, code, precision, alternate, add_dot_0, no_neg_0):
    """Equivalent of PyOS_double_to_string; returns (negative, body)."""
    upper = code in ("E", "F", "G")
    code = code.lower()

    if math.isnan(x):
        return False, "NAN" if upper else "nan"
    negative = math.copysign(1.0, x) < 0
    if math.isinf(x):
        return negative, "INF" if upper else "inf"

    x = abs(x)
    if code == "e":
        precision += 1
        digits, decpt = _significant_digits(x, precision)
    elif code == "f":
        digits, decpt = _fixed_digits(x, precision)
    elif code == "g":
        if precision == 0:
            precision = 1
        digits, decpt = _significant_digits(x, precision)
    else:
        digits, decpt = _shortest_digits(x)

    if no_neg_0 and digits == "0":
        negative = False

    use_exp = False
    end = len(digits)
    if code == "e":
        use_exp = True
        end = precision
    elif code == "f":
        end = decpt + precision
    elif code == "g":
        if decpt <= -4 or decpt > (precision - 1 if add_dot_0 else precision):
            use_exp = True
        if alternate:
            end = precision
    else:
        if decpt <= -4 or decpt > 16:
            use_exp = True

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1

    if not use_exp and add_dot_0:
        end = max(end, decpt + 1)
    else:
        end = max(end, decpt)

    if decpt <= 0:
        body = "0." + "0" * -decpt + digits + "0" * (end - decpt - len(digits))
    elif decpt < len(digits):
        body = digits[:decpt] + "." + digits[decpt:] + "0" * (end - len(digits))
    else:
        body = digits + "0" * (decpt - len(digits)) + "." + "0" * (end - decpt)

    if body.endswith(".") and not alternate:
        body = body[:-1]

    if use_exp:
        e = "E" if upper else "e"
        body += e + ("-" if exp < 0 else "+") + str(abs(exp)).rjust(2, "0")

    return negative, body


def _group(digits, min_width, sep):
    if not sep:
        return digits.rjust(min_width, "0")
    chunks = []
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
    if not spec:
        return str(float(x))
    (fill, align, sign, no_neg_0, alternate,
     width, sep, precision, type_) = _parse(spec)

    add_dot_0 = False
    default_precision = 6
    code = type_
    percent = ""
    if code == "":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    elif code == "n":
        code = "g"
    elif code == "%":
        code = "f"
        x *= 100
        percent = "%"

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    negative, body = _double_to_string(
        x, code, precision, alternate, add_dot_0, no_neg_0)
    body += percent

    n_int = 0
    while n_int < len(body) and body[n_int] in "0123456789":
        n_int += 1
    int_part, rest = body[:n_int], body[n_int:]

    if negative:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""

    if int_part:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign_char) - len(rest)
        int_part = _group(int_part, min_width, sep)

    padding = width - (len(sign_char) + len(int_part) + len(rest))
    number = int_part + rest
    if padding <= 0:
        return sign_char + number
    if align == "<":
        return sign_char + number + fill * padding
    if align == "=":
        return sign_char + fill * padding + number
    if align == "^":
        left = padding // 2
        return fill * left + sign_char + number + fill * (padding - left)
    return fill * padding + sign_char + number
