"""Pure-Python reimplementation of format(float, spec) as in CPython 3.11."""
import math
import sys

_ALIGNS = ("<", ">", "=", "^")
_INT_MAX = 2147483647
# No finite double has more significant digits or decimal places than this.
_EXACT_LIMIT = 1100


def _read_int(spec, pos):
    value = 0
    start = pos
    while pos < len(spec) and spec[pos].isdecimal():
        value = value * 10 + int(spec[pos])
        if value > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (value if pos > start else -1), pos


def _parse(spec):
    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    sign = ""
    fill_given = align_given = False
    z = alt = False
    sep = ""

    if n >= 2 and spec[1] in _ALIGNS:
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGNS:
        align = spec[0]
        align_given = True
        pos = 1
    if pos < n and spec[pos] in ("+", "-", " "):
        sign = spec[pos]
        pos += 1
    if pos < n and spec[pos] == "z":
        z = True
        pos += 1
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1
    if not fill_given and pos < n and spec[pos] == "0":
        fill = "0"
        if not align_given:
            align = "="
        pos += 1
    width, pos = _read_int(spec, pos)
    if pos < n and spec[pos] == ",":
        sep = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if pos < n and spec[pos] == "," and sep == "_":
        raise ValueError("Cannot specify both ',' and '_'.")
    precision = -1
    if pos < n and spec[pos] == ".":
        precision, pos = _read_int(spec, pos + 1)
        if precision == -1:
            raise ValueError("Format specifier missing precision")
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    ftype = spec[pos] if pos < n else ""

    if ftype not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and ftype == "n":
        raise ValueError("Cannot specify a separator with 'n'")
    return fill, align, sign, z, alt, width, sep, precision, ftype


def _shortest_digits(x):
    """Digits and decimal point position of repr(x), for finite x >= 0."""
    mantissa, _, exp = repr(x).partition("e")
    intpart, _, frac = mantissa.partition(".")
    raw = intpart + frac
    stripped = raw.lstrip("0")
    decpt = len(intpart) - (len(raw) - len(stripped)) + int(exp or 0)
    digits = stripped.rstrip("0")
    if not digits:
        return "0", 1
    return digits, decpt


def _round_div(num, den):
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and q & 1):
        q += 1
    return q


def _significant_digits(x, count):
    """Round finite x >= 0 to count significant digits (half-even)."""
    if x == 0:
        return "0", 1
    count = min(count, _EXACT_LIMIT)
    num, den = x.as_integer_ratio()

    # Find k such that 10**k <= x < 10**(k+1).
    def at_least(k):
        if k >= 0:
            return num >= den * 10 ** k
        return num * 10 ** -k >= den

    k = len(str(num)) - len(str(den))
    while not at_least(k):
        k -= 1
    while at_least(k + 1):
        k += 1

    shift = count - 1 - k
    if shift >= 0:
        q = _round_div(num * 10 ** shift, den)
    else:
        q = _round_div(num, den * 10 ** -shift)
    if q == 10 ** count:
        q //= 10
        k += 1
    return str(q).rstrip("0"), k + 1


def _fixed_digits(x, places):
    """Round finite x >= 0 to the given number of decimal places."""
    places = min(places, _EXACT_LIMIT)
    num, den = x.as_integer_ratio()
    q = _round_div(num * 10 ** places, den)
    if q == 0:
        return "0", 1
    s = str(q)
    return s.rstrip("0"), len(s) - places


def _float_to_string(x, code, precision, alt, add_dot_0, z):
    """Equivalent of PyOS_double_to_string. Returns (negative, body)."""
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
    elif code == "e":
        precision += 1
        digits, decpt = _significant_digits(x, precision)
    elif code == "f":
        digits, decpt = _fixed_digits(x, precision)
    else:
        precision = precision or 1
        digits, decpt = _significant_digits(x, precision)

    if z and digits == "0":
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
        use_exp = decpt <= -4 or decpt > limit
        if alt:
            vend = precision
    else:
        use_exp = decpt <= -4 or decpt > 16

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1

    vstart = decpt - 1 if decpt <= 0 else 0
    if not use_exp and add_dot_0:
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    full = "0" * -vstart + digits + "0" * (vend - ndigits)
    point = decpt - vstart
    body = full[:point] + "." + full[point:]
    if body.endswith(".") and not alt:
        body = body[:-1]
    if use_exp:
        exp_digits = str(abs(exp)).rjust(2, "0")
        body += ("E" if upper else "e") + ("-" if exp < 0 else "+") + exp_digits
    return negative, body


def _group(digits, sep, min_width):
    if not sep:
        return digits.rjust(min_width, "0")
    chunks = []
    remaining = len(digits)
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
    if spec == "":
        return repr(float(x))
    x = float(x)
    fill, align, sign, z, alt, width, sep, precision, ftype = _parse(spec)

    if precision > _INT_MAX:
        raise ValueError("precision too big")

    code = ftype
    add_dot_0 = False
    default_precision = 6
    percent = ""
    if code == "":
        code = "r"
        add_dot_0 = True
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

    negative, body = _float_to_string(x, code, precision, alt, add_dot_0, z)
    body += percent

    if negative:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""

    n_int = 0
    while n_int < len(body) and body[n_int] in "0123456789":
        n_int += 1
    int_digits, rest = body[:n_int], body[n_int:]

    if int_digits:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign_char) - len(rest)
        int_digits = _group(int_digits, sep, min_width)

    padding = max(0, width - len(sign_char) - len(int_digits) - len(rest))
    left = middle = right = 0
    if align == "<":
        right = padding
    elif align == "^":
        left = padding // 2
        right = padding - left
    elif align == "=":
        middle = padding
    else:
        left = padding

    return (fill * left + sign_char + fill * middle
            + int_digits + rest + fill * right)
