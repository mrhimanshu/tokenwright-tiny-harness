import math
import sys

_ALIGN = "<>=^"
_CAP = 1100  # a double has no nonzero digits beyond this many places


def _parse(spec):
    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_set = align_set = False
    if n >= 2 and spec[1] in _ALIGN:
        fill, align = spec[0], spec[1]
        fill_set = align_set = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGN:
        align = spec[0]
        align_set = True
        pos = 1

    def peek():
        return spec[pos] if pos < n else ""

    def integer():
        nonlocal pos
        value = None
        while pos < n and spec[pos].isdecimal():
            value = (value or 0) * 10 + int(spec[pos])
            if value > sys.maxsize:
                raise ValueError("Too many decimal digits in format string")
            pos += 1
        return value

    sign = ""
    if peek() in ("+", "-", " "):
        sign = peek()
        pos += 1
    z = alt = False
    if peek() == "z":
        z = True
        pos += 1
    if peek() == "#":
        alt = True
        pos += 1
    if not fill_set and peek() == "0":
        fill = "0"
        if not align_set:
            align = "="
        pos += 1
    width = integer()
    if width is None:
        width = -1
    sep = ""
    if peek() == ",":
        sep = ","
        pos += 1
    if peek() == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if peek() == ",":
        if sep == "_":
            raise ValueError("Cannot specify both ',' and '_'.")
    precision = None
    if peek() == ".":
        pos += 1
        precision = integer()
        if precision is None:
            raise ValueError("Format specifier missing precision")
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = peek()
    if typ not in ("", "e", "E", "f", "F", "g", "G", "n", "%"):
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and typ == "n":
        raise ValueError("Cannot specify separator with 'n'")
    return fill, align, sign, z, alt, width, sep, precision, typ


def _round_div(a, b):
    q, r = divmod(a, b)
    if 2 * r > b or (2 * r == b and q & 1):
        q += 1
    return q


def _strip(s, exp):
    """digits string times 10**exp -> (stripped digits, decimal point position)"""
    decpt = len(s) + exp
    return s.rstrip("0"), decpt


def _repr_digits(x):
    if x == 0:
        return "0", 1
    mant, _, e = repr(x).partition("e")
    ip, _, fp = mant.partition(".")
    raw = ip + fp
    s = raw.lstrip("0")
    decpt = len(ip) - (len(raw) - len(s)) + int(e or 0)
    return s.rstrip("0"), decpt


def _fixed_digits(x, places):
    if x == 0:
        return "0", 1
    places = min(places, _CAP)
    num, den = x.as_integer_ratio()
    q = _round_div(num * 10 ** places, den)
    if q == 0:
        return "", -places
    return _strip(str(q), -places)


def _sig_digits(x, count):
    if x == 0:
        return "0", 1
    count = min(count, _CAP)
    num, den = x.as_integer_ratio()

    def at_least(k):  # x >= 10**k
        if k >= 0:
            return num >= den * 10 ** k
        return num * 10 ** -k >= den

    k = math.floor(math.log10(x))
    while not at_least(k):
        k -= 1
    while at_least(k + 1):
        k += 1
    shift = k - count + 1
    if shift >= 0:
        q = _round_div(num, den * 10 ** shift)
    else:
        q = _round_div(num * 10 ** -shift, den)
    return _strip(str(q), shift)


def _to_string(x, code, precision, add_dot_0, alt, z):
    """Equivalent of CPython's PyOS_double_to_string."""
    upper = code in ("E", "F", "G")
    low = code.lower()
    if math.isnan(x):
        return "NAN" if upper else "nan"
    negative = math.copysign(1.0, x) < 0
    if math.isinf(x):
        s = "-inf" if negative else "inf"
        return s.upper() if upper else s
    x = abs(x)
    if low == "e":
        precision += 1
        digits, decpt = _sig_digits(x, precision)
    elif low == "f":
        digits, decpt = _fixed_digits(x, precision)
    elif low == "g":
        precision = precision or 1
        digits, decpt = _sig_digits(x, precision)
    else:
        digits, decpt = _repr_digits(x)

    if z and negative and digits.strip("0") == "":
        negative = False

    use_exp = False
    vend = len(digits)
    if low == "e":
        use_exp = True
        vend = precision
    elif low == "f":
        vend = decpt + precision
    elif low == "g":
        if decpt <= -4 or decpt > (precision - 1 if add_dot_0 else precision):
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
    vstart = decpt - 1 if decpt <= 0 else 0
    if not use_exp and add_dot_0:
        vend = vend if vend > decpt else decpt + 1
    else:
        vend = vend if vend > decpt else decpt

    # virtual digit string covering positions [vstart, vend)
    full = "0" * -vstart + digits + "0" * (vend - len(digits))
    point = decpt - vstart
    out = full[:point] + "." + full[point:]
    if not alt and out.endswith("."):
        out = out[:-1]
    if use_exp:
        out += ("E" if upper else "e") + ("-" if exp < 0 else "+") + str(abs(exp)).rjust(2, "0")
    return "-" + out if negative else out


def _group(digits, min_width, sep):
    if not sep:
        return digits.rjust(min_width, "0")
    groups = []
    remaining = len(digits)
    while True:
        size = min(3, max(remaining, min_width, 1))
        take = max(0, min(remaining, size))
        groups.append("0" * (size - take) + digits[remaining - take:remaining])
        remaining -= take
        min_width -= size
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return sep.join(reversed(groups))


def ffmt(x: float, spec: str) -> str:
    if spec == "":
        return repr(float(x))
    fill, align, sign, z, alt, width, sep, precision, typ = _parse(spec)
    if precision is not None and precision > 2147483647:
        raise ValueError("precision too big")
    x = float(x)
    code = typ
    add_dot_0 = False
    default_precision = 6
    if code == "":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    elif code == "n":
        code = "g"
    if precision is None:
        precision = default_precision
    elif code == "r":
        code = "g"
    percent = code == "%"
    if percent:
        code = "f"
        x *= 100.0

    body = _to_string(x, code, precision, add_dot_0, alt, z)
    if percent:
        body += "%"
    negative = body.startswith("-")
    if negative:
        body = body[1:]

    i = 0
    while i < len(body) and body[i] in "0123456789":
        i += 1
    digits, rest = body[:i], body[i:]

    if sign == "+":
        sign_char = "-" if negative else "+"
    elif sign == " ":
        sign_char = "-" if negative else " "
    else:
        sign_char = "-" if negative else ""

    if digits:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign_char) - len(rest)
        digits = _group(digits, min_width, sep)

    padding = width - len(sign_char) - len(digits) - len(rest)
    number = digits + rest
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
