"""Pure reimplementation of format(float, spec) as done by CPython 3.11."""

import math
import sys
import unicodedata

_INT_MAX = 2**31 - 1


def _get_integer(spec, pos):
    """Read a run of (Unicode) decimal digits. Return (value or -1, new pos)."""
    value = 0
    start = pos
    while pos < len(spec):
        digit = unicodedata.decimal(spec[pos], None)
        if digit is None:
            break
        if value > (sys.maxsize - digit) // 10:
            raise ValueError("Too many decimal digits in format string")
        value = value * 10 + digit
        pos += 1
    return (value if pos > start else -1), pos


def _parse(spec):
    fill = " "
    align = ">"
    sign = ""
    fill_specified = align_specified = no_neg_0 = alternate = False
    pos = 0
    end = len(spec)

    if end - pos >= 2 and spec[pos + 1] in "<>=^":
        fill, align = spec[pos], spec[pos + 1]
        fill_specified = align_specified = True
        pos += 2
    elif end - pos >= 1 and spec[pos] in "<>=^":
        align = spec[pos]
        align_specified = True
        pos += 1
    if pos < end and spec[pos] in "+- ":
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

    thousands = ""
    if pos < end and spec[pos] == ",":
        thousands = ","
        pos += 1
    if pos < end and spec[pos] == "_":
        if thousands:
            raise ValueError("Cannot specify both ',' and '_'.")
        thousands = "_"
        pos += 1
    if pos < end and spec[pos] == "," and thousands == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < end and spec[pos] == ".":
        pos += 1
        precision, pos = _get_integer(spec, pos)
        if precision == -1:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    ftype = spec[pos] if pos < end else ""
    if ftype == "\0":
        ftype = ""

    if ftype not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code for object of type 'float'")
    if thousands and ftype == "n":
        raise ValueError("Cannot specify a thousands separator with 'n'")

    return (fill, align, sign, no_neg_0, alternate, width, thousands,
            precision, ftype)


def _shortest_digits(x):
    """Digits and decimal point position of the shortest repr of x >= 0."""
    mantissa, _, exponent = repr(x).partition("e")
    int_part, _, frac_part = mantissa.partition(".")
    raw = int_part + frac_part
    stripped = raw.lstrip("0")
    decpt = len(int_part) + int(exponent or 0) - (len(raw) - len(stripped))
    stripped = stripped.rstrip("0")
    if not stripped:
        return "0", 1
    return stripped, decpt


def _rounded_digits(x, mode, ndigits):
    """Correctly rounded (half-even) digits of x >= 0.

    mode 2: ndigits significant digits; mode 3: ndigits after the point.
    """
    if x == 0:
        return "0", 1
    num, den = x.as_integer_ratio()
    k = den.bit_length() - 1          # den == 2**k
    raw = str(num * 5**k)             # x == raw / 10**k exactly
    decpt = len(raw) - k
    digits = raw.rstrip("0")
    keep = ndigits if mode == 2 else decpt + ndigits

    if keep >= len(digits):
        return digits, decpt
    if keep < 0:
        return "0", 1

    head = digits[:keep]
    first = digits[keep]
    if first > "5":
        up = True
    elif first < "5":
        up = False
    elif len(digits) > keep + 1:      # no trailing zeros, so above half
        up = True
    else:
        up = bool(head) and int(head[-1]) % 2 == 1

    if up:
        new = str(int(head or "0") + 1)
        if len(new) > len(head):
            decpt += 1
        head = new
    head = head.rstrip("0")
    if not head:
        return "0", 1
    return head, decpt


def _double_to_string(val, code, precision, add_dot_0, alternate, no_neg_0):
    """Equivalent of PyOS_double_to_string. Return (negative, body)."""
    upper = code in "EFG"
    code = code.lower()

    if math.isnan(val):
        return False, "NAN" if upper else "nan"
    negative = math.copysign(1.0, val) < 0
    if math.isinf(val):
        return negative, "INF" if upper else "inf"

    x = abs(val)
    if code == "r":
        digits, decpt = _shortest_digits(x)
    elif code == "e":
        precision += 1
        digits, decpt = _rounded_digits(x, 2, precision)
    elif code == "f":
        digits, decpt = _rounded_digits(x, 3, precision)
    else:
        if precision == 0:
            precision = 1
        digits, decpt = _rounded_digits(x, 2, precision)

    if no_neg_0 and digits == "0":
        negative = False

    use_exp = False
    vend = len(digits)
    if code == "e":
        use_exp = True
        vend = precision
    elif code == "f":
        vend = decpt + precision
    elif code == "g":
        limit = precision - 1 if add_dot_0 else precision
        if decpt <= -4 or decpt > limit:
            use_exp = True
        if alternate:
            vend = precision
    else:
        if decpt <= -4 or decpt > 16:
            use_exp = True

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1

    vstart = decpt - 1 if decpt <= 0 else 0
    if not use_exp and add_dot_0:
        vend = vend if decpt < vend else decpt + 1
    else:
        vend = vend if decpt < vend else decpt

    # virtual digit string covering positions [vstart, vend)
    full = "0" * -vstart + digits + "0" * (vend - len(digits))
    point = decpt - vstart
    body = full[:point] + "." + full[point:]
    if body.endswith(".") and not alternate:
        body = body[:-1]

    if use_exp:
        exp_digits = str(abs(exp)).rjust(2, "0")
        body += ("E" if upper else "e") + ("-" if exp < 0 else "+") + exp_digits

    return negative, body


def _group(digits, min_width, sep):
    """Equivalent of _PyUnicode_InsertThousandsGrouping."""
    if not sep:
        return digits.rjust(max(min_width, 1), "0")
    groups = []
    remaining = len(digits)
    while True:
        length = min(3, max(remaining, min_width, 1))
        n_zeros = max(0, length - remaining)
        n_chars = max(0, min(remaining, length))
        groups.append("0" * n_zeros + digits[remaining - n_chars:remaining])
        remaining -= n_chars
        min_width -= length
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return sep.join(reversed(groups))


def ffmt(x: float, spec: str) -> str:
    if not spec:
        return str(x)

    (fill, align, sign, no_neg_0, alternate, width, thousands,
     precision, ftype) = _parse(spec)

    if precision > _INT_MAX:
        raise ValueError("precision too big")

    add_dot_0 = False
    default_precision = 6
    code = ftype
    val = float(x)
    percent = ""

    if code == "":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    elif code == "n":
        code = "g"
    elif code == "%":
        code = "f"
        val *= 100
        percent = "%"

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    negative, body = _double_to_string(val, code, precision, add_dot_0,
                                       alternate, no_neg_0)
    body += percent

    if negative:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""

    # split into leading integer digits and the remainder
    n = 0
    while n < len(body) and body[n] in "0123456789":
        n += 1
    int_digits, rest = body[:n], body[n:]

    grouped = ""
    if int_digits:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign_char) - len(rest)
        grouped = _group(int_digits, min_width, thousands)

    number = grouped + rest
    padding = width - len(sign_char) - len(number)
    if padding <= 0:
        return sign_char + number
    if align == "<":
        return sign_char + number + fill * padding
    if align == "^":
        left = padding // 2
        return fill * left + sign_char + number + fill * (padding - left)
    if align == "=":
        return sign_char + fill * padding + number
    return fill * padding + sign_char + number
