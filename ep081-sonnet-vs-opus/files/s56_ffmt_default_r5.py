"""Pure-Python reimplementation of format(float, spec) as in CPython 3.11."""

import math

_ALIGN = ("<", ">", "=", "^")
_SSIZE_MAX = 2**63 - 1
_INT_MAX = 2**31 - 1
# No double has more than this many significant digits or decimal places,
# so anything requested beyond it is just zeros.
_EXACT_LIMIT = 1100


def _read_int(spec, pos):
    value = 0
    start = pos
    while pos < len(spec) and spec[pos].isdecimal():
        value = value * 10 + int(spec[pos])
        if value > _SSIZE_MAX:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (value if pos > start else None), pos


def _parse(spec):
    pos = 0
    end = len(spec)
    fill = " "
    align = ">"
    fill_given = align_given = False
    sign = ""
    no_neg_zero = alt = False
    grouping = ""
    precision = None
    ftype = ""

    if end - pos >= 2 and spec[pos + 1] in _ALIGN:
        fill, align = spec[pos], spec[pos + 1]
        fill_given = align_given = True
        pos += 2
    elif end - pos >= 1 and spec[pos] in _ALIGN:
        align = spec[pos]
        align_given = True
        pos += 1

    if pos < end and spec[pos] in ("+", "-", " "):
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
        if not align_given:
            align = "="
        pos += 1

    width, pos = _read_int(spec, pos)

    if pos < end and spec[pos] == ",":
        grouping = ","
        pos += 1
    if pos < end and spec[pos] == "_":
        if grouping:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = "_"
        pos += 1
    if pos < end and spec[pos] == ",":
        if grouping == "_":
            raise ValueError("Cannot specify both ',' and '_'.")

    if pos < end and spec[pos] == ".":
        pos += 1
        precision, pos = _read_int(spec, pos)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    if end - pos == 1:
        ftype = spec[pos]

    if ftype not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code for object of type 'float'")
    if grouping and ftype == "n":
        raise ValueError("Cannot specify a grouping option with 'n'.")

    return (fill, align, sign, no_neg_zero, alt, width, grouping,
            precision, ftype)


def _div_half_even(num, den):
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and q & 1):
        q += 1
    return q


def _shortest_digits(x):
    """Return (digits, decpt) for the shortest repr of a finite x >= 0."""
    if x == 0:
        return "0", 1
    mantissa, _, exponent = float.__repr__(x).partition("e")
    int_part, _, frac_part = mantissa.partition(".")
    raw = int_part + frac_part
    stripped = raw.lstrip("0")
    decpt = len(int_part) - (len(raw) - len(stripped)) + int(exponent or 0)
    return stripped.rstrip("0"), decpt


def _significant_digits(x, ndigits):
    """Round finite x >= 0 to ndigits significant digits."""
    if x == 0:
        return "0", 1
    ndigits = min(ndigits, _EXACT_LIMIT)
    num, den = x.as_integer_ratio()
    k = len(str(num)) - len(str(den))
    if (num < den * 10**k) if k >= 0 else (num * 10**-k < den):
        k -= 1
    shift = ndigits - 1 - k
    if shift >= 0:
        q = _div_half_even(num * 10**shift, den)
    else:
        q = _div_half_even(num, den * 10**-shift)
    if q == 10**ndigits:
        q //= 10
        k += 1
    return str(q).rstrip("0"), k + 1


def _fixed_digits(x, places):
    """Round finite x >= 0 to the given number of decimal places."""
    if x == 0:
        return "0", 1
    used = min(places, _EXACT_LIMIT)
    num, den = x.as_integer_ratio()
    q = _div_half_even(num * 10**used, den)
    if q == 0:
        return "0", 1
    text = str(q)
    return text.rstrip("0"), len(text) - used


def _convert(x, code, precision, alt, add_dot_0, no_neg_zero):
    """Mimic PyOS_double_to_string. Return (negative, body)."""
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

    if no_neg_zero and digits == "0":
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
        use_exp = decpt <= -4 or decpt > limit
        if alt:
            vend = precision
    else:
        use_exp = decpt <= -4 or decpt > 16

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1

    if not use_exp and add_dot_0:
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    if decpt <= 0:
        body = ("0." + "0" * -decpt + digits
                + "0" * (vend - len(digits)))
    else:
        padded = digits + "0" * (vend - len(digits))
        body = padded[:decpt] + "." + padded[decpt:]

    if not alt and body.endswith("."):
        body = body[:-1]

    if use_exp:
        body += ("E" if upper else "e") + ("-" if exp < 0 else "+")
        body += str(abs(exp)).rjust(2, "0")

    return negative, body


def _group(digits, min_width, sep):
    """Mimic _PyUnicode_InsertThousandsGrouping, including zero padding."""
    remaining = len(digits)
    if not sep:
        return "0" * (min_width - remaining) + digits

    chunks = []  # built from right to left
    while True:
        size = min(3, max(remaining, min_width, 1))
        zeros = max(0, size - remaining)
        chars = max(0, min(remaining, size))
        chunks.append("0" * zeros + digits[remaining - chars:remaining])
        remaining -= chars
        min_width -= size
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return sep.join(reversed(chunks))


def ffmt(x: float, spec: str) -> str:
    (fill, align, sign, no_neg_zero, alt, width, grouping,
     precision, ftype) = _parse(spec)

    if precision is not None and precision > _INT_MAX:
        raise ValueError("precision too big")

    x = float(x)
    code = ftype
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
        x *= 100
        percent = True

    if precision is None:
        precision = default_precision
    elif code == "r":
        code = "g"

    negative, body = _convert(x, code, precision, alt, add_dot_0, no_neg_zero)
    if percent:
        body += "%"

    n = 0
    while n < len(body) and body[n] in "0123456789":
        n += 1
    int_digits, rest = body[:n], body[n:]

    if negative:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""

    width = width or 0
    grouped = ""
    if int_digits:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign_char) - len(rest)
        grouped = _group(int_digits, min_width, grouping)

    padding = max(0, width - len(sign_char) - len(grouped) - len(rest))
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

    return (fill * left + sign_char + fill * inner + grouped + rest
            + fill * right)
