"""Pure-Python reimplementation of format(float, spec) as in CPython 3.11."""
import math
import sys

_ALIGNS = ("<", ">", "=", "^")
_INT_MAX = 2**31 - 1


def _read_integer(spec, pos):
    """Read a run of (Unicode) decimal digits; return (value or None, new_pos)."""
    start = pos
    value = 0
    while pos < len(spec) and spec[pos].isdecimal():
        value = value * 10 + int(spec[pos])
        if value > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (value if pos > start else None), pos


def _parse(spec):
    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_given = align_given = False

    if n >= 2 and spec[1] in _ALIGNS:
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGNS:
        align = spec[0]
        align_given = True
        pos = 1

    sign = ""
    if pos < n and spec[pos] in ("+", "-", " "):
        sign = spec[pos]
        pos += 1

    no_neg_zero = False
    if pos < n and spec[pos] == "z":
        no_neg_zero = True
        pos += 1

    alt = False
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1

    if not fill_given and pos < n and spec[pos] == "0":
        fill = "0"
        if not align_given:
            align = "="
        pos += 1

    width, pos = _read_integer(spec, pos)

    grouping = ""
    if pos < n and spec[pos] == ",":
        grouping = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if grouping:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        if grouping == "_":
            raise ValueError("Cannot specify both ',' and '_'.")

    precision = None
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, pos = _read_integer(spec, pos)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    ftype = spec[pos] if pos < n else ""

    if ftype not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code for object of type 'float'")
    if grouping and ftype == "n":
        raise ValueError("Cannot specify a grouping with 'n'")

    return (fill, align, sign, no_neg_zero, alt, width, grouping,
            precision, ftype)


def _shortest_digits(x):
    """Shortest round-trip digits of a finite non-negative float."""
    text = repr(x)
    mantissa, _, exponent = text.partition("e")
    int_part, _, frac_part = mantissa.partition(".")
    raw = int_part + frac_part
    digits = raw.lstrip("0")
    if not digits:
        return "0", 1
    decpt = len(int_part) + int(exponent or "0") - (len(raw) - len(digits))
    return digits.rstrip("0"), decpt


def _exact_digits(x):
    """All the digits of the exact binary value: 0.d1d2d3... * 10**decpt."""
    num, den = x.as_integer_ratio()
    if num == 0:
        return "0", 1
    k = den.bit_length() - 1  # den == 2**k
    s = str(num * 5**k)
    decpt = len(s) - k
    return s.rstrip("0"), decpt


def _round_digits(digits, decpt, count):
    """Round half even, keeping `count` leading digits (count may be <= 0)."""
    if digits == "0" or count >= len(digits):
        return digits, decpt
    if count < 0:
        return "0", 1
    head = int(digits[:count] or "0")
    rest = digits[count:]  # has no trailing zeros
    if rest > "5" or (rest == "5" and head % 2 == 1):
        head += 1
    if head == 0:
        return "0", 1
    s = str(head)
    decpt += len(s) - count
    return s.rstrip("0"), decpt


def _to_string(x, code, precision, alt, add_dot_0, no_neg_zero):
    """Equivalent of PyOS_double_to_string; returns (negative, body)."""
    upper = code in ("E", "F", "G")
    code = code.lower()

    if math.isnan(x):
        return False, "NAN" if upper else "nan"
    negative = math.copysign(1.0, x) < 0
    if math.isinf(x):
        return negative, "INF" if upper else "inf"
    x = abs(x)

    if code == "r":
        digits, decpt = _shortest_digits(x)
    else:
        digits, decpt = _exact_digits(x)
        if code == "e":
            precision += 1
            digits, decpt = _round_digits(digits, decpt, precision)
        elif code == "f":
            digits, decpt = _round_digits(digits, decpt, decpt + precision)
        else:
            if precision == 0:
                precision = 1
            digits, decpt = _round_digits(digits, decpt, precision)

    if no_neg_zero and negative and digits == "0":
        negative = False

    ndigits = len(digits)
    vend = ndigits
    use_exp = False
    if code == "e":
        use_exp = True
        vend = precision
    elif code == "f":
        vend = decpt + precision
    elif code == "g":
        limit = precision - 1 if add_dot_0 else precision
        if decpt <= -4 or decpt > limit:
            use_exp = True
        if alt:
            vend = precision
    else:
        if decpt <= -4 or decpt > 16:
            use_exp = True

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1

    if not use_exp and add_dot_0:
        vend = vend if vend > decpt else decpt + 1
    else:
        vend = vend if vend > decpt else decpt

    if decpt <= 0:
        body = ("0." + "0" * (-decpt) + digits
                + "0" * (vend - ndigits))
    elif decpt <= ndigits:
        body = (digits[:decpt] + "." + digits[decpt:]
                + "0" * (vend - ndigits))
    else:
        body = digits + "0" * (decpt - ndigits) + "." + "0" * (vend - decpt)

    if body.endswith(".") and not alt:
        body = body[:-1]

    if use_exp:
        body += (("E" if upper else "e") + ("-" if exp < 0 else "+")
                 + str(abs(exp)).rjust(2, "0"))
    return negative, body


def _group(digits, sep, min_width):
    """Insert thousands separators, zero padding up to min_width."""
    if not sep:
        return "0" * max(0, min_width - len(digits)) + digits
    remaining = len(digits)
    pieces = []
    while True:
        size = min(3, max(remaining, min_width, 1))
        zeros = max(0, size - remaining)
        chars = max(0, min(remaining, size))
        pieces.append("0" * zeros + digits[remaining - chars:remaining])
        remaining -= chars
        min_width -= size
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return sep.join(reversed(pieces))


def ffmt(x: float, spec: str) -> str:
    if not spec:
        return str(float(x))

    (fill, align, sign, no_neg_zero, alt, width, grouping,
     precision, ftype) = _parse(spec)

    if precision is not None and precision > _INT_MAX:
        raise ValueError("precision too big")

    x = float(x)
    code = ftype
    add_dot_0 = False
    default_precision = 6
    percent = False

    if code == "":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    elif code == "n":
        code = "g"
    elif code == "%":
        code = "f"
        x *= 100
        percent = True

    if precision is None:
        precision = default_precision
    elif code == "r":
        code = "g"

    negative, body = _to_string(x, code, precision, alt, add_dot_0,
                                no_neg_zero)
    if percent:
        body += "%"

    # Split into the leading integer digits and everything after them.
    end = 0
    while end < len(body) and body[end] in "0123456789":
        end += 1
    int_digits, remainder = body[:end], body[end:]

    if negative:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""

    width = -1 if width is None else width
    other = len(sign_char) + len(remainder)

    if int_digits:
        min_width = width - other if (fill == "0" and align == "=") else 0
        int_digits = _group(int_digits, grouping, min_width)

    padding = max(0, width - other - len(int_digits))
    left = inner = right = 0
    if align == "<":
        right = padding
    elif align == "^":
        left = padding // 2
        right = padding - left
    elif align == "=":
        inner = padding
    else:
        left = padding

    return (fill * left + sign_char + fill * inner + int_digits
            + remainder + fill * right)
