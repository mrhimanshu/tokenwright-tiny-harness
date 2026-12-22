"""Pure-Python reimplementation of format(float, spec) as in CPython 3.11."""

import math
import sys

_INT_MAX = 2147483647
# No double has more significant digits (or decimal places) than this;
# anything beyond it is zero padding.
_DIGIT_CAP = 1100


def _parse(spec):
    fill, align, sign = " ", None, ""
    no_neg_zero = alt = fill_given = False
    pos, end = 0, len(spec)

    if end - pos >= 2 and spec[pos + 1] in "<>=^":
        fill, align = spec[pos], spec[pos + 1]
        fill_given = True
        pos += 2
    elif end - pos >= 1 and spec[pos] in "<>=^":
        align = spec[pos]
        pos += 1
    if pos < end and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1
    if pos < end and spec[pos] == "z":
        no_neg_zero = True
        pos += 1
    if pos < end and spec[pos] == "#":
        alt = True
        pos += 1
    if not fill_given and pos < end and spec[pos] == "0":
        fill = "0"
        if align is None:
            align = "="
        pos += 1

    def integer(pos):
        value, start = 0, pos
        while pos < end and spec[pos].isdecimal():
            value = value * 10 + int(spec[pos])
            if value > sys.maxsize:
                raise ValueError("Too many decimal digits in format string")
            pos += 1
        return (value if pos > start else None), pos

    width, pos = integer(pos)

    grouping = ""
    if pos < end and spec[pos] == ",":
        grouping = ","
        pos += 1
    if pos < end and spec[pos] == "_":
        if grouping:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = "_"
        pos += 1
    if pos < end and spec[pos] == "," and grouping == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    precision = None
    if pos < end and spec[pos] == ".":
        precision, pos = integer(pos + 1)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    ftype = spec[pos] if pos < end else ""

    if ftype not in ("", "e", "E", "f", "F", "g", "G", "n", "%"):
        raise ValueError("Unknown format code for object of type 'float'")
    if grouping and ftype == "n":
        raise ValueError("Cannot specify grouping with 'n'")

    return (fill, align or ">", sign, no_neg_zero, alt,
            -1 if width is None else width, grouping, precision, ftype)


def _round_div(num, den):
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and q & 1):
        q += 1
    return q


def _shortest_digits(v):
    s = repr(v)
    mantissa, _, exp = s.partition("e")
    intpart, _, frac = mantissa.partition(".")
    raw = intpart + frac
    stripped = raw.lstrip("0")
    if not stripped:
        return "0", 1
    decpt = len(intpart) - (len(raw) - len(stripped)) + int(exp or 0)
    return stripped.rstrip("0"), decpt


def _fixed_digits(v, places):
    """Round v to a number of decimal places; return (digits, decpt)."""
    places = min(places, _DIGIT_CAP)
    num, den = v.as_integer_ratio()
    q = _round_div(num * 10 ** places, den)
    if q == 0:
        return "0", 1
    s = str(q)
    return s.rstrip("0"), len(s) - places


def _significant_digits(v, n):
    """Round v to n significant digits; return (digits, decpt)."""
    if v == 0:
        return "0", 1
    n = min(n, _DIGIT_CAP)
    num, den = v.as_integer_ratio()

    def at_least_pow10(k):
        if k >= 0:
            return num >= den * 10 ** k
        return num * 10 ** -k >= den

    k = len(str(num)) - len(str(den))
    while at_least_pow10(k):
        k += 1
    while not at_least_pow10(k - 1):
        k -= 1
    # now 10**(k-1) <= v < 10**k
    shift = n - k
    if shift >= 0:
        q = _round_div(num * 10 ** shift, den)
    else:
        q = _round_div(num, den * 10 ** -shift)
    s = str(q)
    decpt = k + (len(s) - n)
    return s.rstrip("0"), decpt


def _double_to_string(x, code, precision, alt, add_dot_0, no_neg_zero):
    upper = code in "EFG"
    code = code.lower()

    if math.isnan(x):
        return "NAN" if upper else "nan"
    if math.isinf(x):
        s = "inf" if x > 0 else "-inf"
        return s.upper() if upper else s

    negative = math.copysign(1.0, x) < 0
    v = abs(x)

    if code == "r":
        digits, decpt = _shortest_digits(v)
    elif code == "e":
        precision += 1
        digits, decpt = _significant_digits(v, precision)
    elif code == "f":
        digits, decpt = _fixed_digits(v, precision)
    else:
        if precision == 0:
            precision = 1
        digits, decpt = _significant_digits(v, precision)

    if no_neg_zero and negative and digits.strip("0") == "":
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
        end = end if decpt < end else decpt + 1
    else:
        end = end if decpt < end else decpt

    # Virtual digit string covering positions [start, end).
    body = "0" * -start + digits + "0" * (end - len(digits))
    point = decpt - start
    result = body[:point] + "." + body[point:]
    if not alt and result.endswith("."):
        result = result[:-1]
    if use_exp:
        result += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).rjust(2, "0")
    if upper:
        result = result.upper()
    return "-" + result if negative else result


def _group(digits, sep, min_width):
    if not sep:
        return digits.rjust(min_width, "0")
    parts = []
    remaining = len(digits)
    while True:
        size = min(3, max(remaining, min_width, 1))
        zeros = max(0, size - remaining)
        chars = max(0, min(remaining, size))
        parts.append("0" * zeros + digits[remaining - chars:remaining])
        remaining -= chars
        min_width -= size
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return sep.join(reversed(parts))


def ffmt(x: float, spec: str) -> str:
    if spec == "":
        return str(float(x))
    (fill, align, sign_opt, no_neg_zero, alt,
     width, grouping, precision, ftype) = _parse(spec)

    if precision is not None and precision > _INT_MAX:
        raise ValueError("precision too big")

    add_dot_0 = False
    add_pct = False
    code = ftype
    default_precision = 6
    if code == "":
        code = "r"
        add_dot_0 = True
        default_precision = 0
    elif code == "n":
        code = "g"
    elif code == "%":
        code = "f"
        x *= 100
        add_pct = True

    if precision is None:
        precision = default_precision
    elif code == "r":
        code = "g"

    text = _double_to_string(x, code, precision, alt, add_dot_0, no_neg_zero)
    if add_pct:
        text += "%"

    negative = text.startswith("-")
    if negative:
        text = text[1:]

    n = 0
    while n < len(text) and text[n] in "0123456789":
        n += 1
    digits, rest = text[:n], text[n:]

    if negative:
        sign = "-"
    elif sign_opt in ("+", " "):
        sign = sign_opt
    else:
        sign = ""

    if digits:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign) - len(rest)
        digits = _group(digits, grouping, max(min_width, 0))

    body = digits + rest
    pad = width - len(sign) - len(body)
    if pad <= 0:
        return sign + body
    if align == "<":
        return sign + body + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + sign + body + fill * (pad - left)
    if align == "=":
        return sign + fill * pad + body
    return fill * pad + sign + body
