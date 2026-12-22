import math

_ALIGN = ("<", ">", "=", "^")
_MAXSIZE = 2**63 - 1
_INT_MAX = 2**31 - 1


def _get_integer(spec, pos):
    acc = 0
    start = pos
    while pos < len(spec) and spec[pos].isdecimal():
        d = int(spec[pos])
        if acc > (_MAXSIZE - d) // 10:
            raise ValueError("Too many decimal digits in format string")
        acc = acc * 10 + d
        pos += 1
    return (acc if pos > start else -1), pos


def _parse(spec):
    n = len(spec)
    pos = 0
    fill, align, sign = " ", ">", ""
    fill_specified = align_specified = False

    if n - pos >= 2 and spec[pos + 1] in _ALIGN:
        fill, align = spec[pos], spec[pos + 1]
        fill_specified = align_specified = True
        pos += 2
    elif n - pos >= 1 and spec[pos] in _ALIGN:
        align = spec[pos]
        align_specified = True
        pos += 1

    if pos < n and spec[pos] in ("+", "-", " "):
        sign = spec[pos]
        pos += 1

    no_neg_0 = False
    if pos < n and spec[pos] == "z":
        no_neg_0 = True
        pos += 1

    alt = False
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1

    if not fill_specified and pos < n and spec[pos] == "0":
        fill = "0"
        if not align_specified:
            align = "="
        pos += 1

    width, pos = _get_integer(spec, pos)

    sep = ""
    if pos < n and spec[pos] == ",":
        sep = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        if sep == "_":
            raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, pos = _get_integer(spec, pos)
        if precision == -1:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    ftype = spec[pos] if n - pos == 1 else ""

    if ftype not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code")
    if sep and ftype == "n":
        raise ValueError("Cannot specify a separator with 'n'")

    return fill, align, sign, no_neg_0, alt, width, sep, precision, ftype


def _shortest_digits(a):
    """Shortest round-tripping digits and decimal point position (a >= 0)."""
    if a == 0:
        return "0", 1
    s = repr(a)
    mantissa, _, exp = s.partition("e")
    exp = int(exp) if exp else 0
    ip, _, fp = mantissa.partition(".")
    raw = ip + fp
    stripped = raw.lstrip("0")
    decpt = len(ip) + exp - (len(raw) - len(stripped))
    return stripped.rstrip("0"), decpt


def _round_div(num, den):
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and q & 1):
        q += 1
    return q


def _fixed_digits(a, places):
    """Correctly rounded digits with `places` digits after the point."""
    if a == 0:
        return "0", 1
    num, den = a.as_integer_ratio()
    # den is 2**k, so there are at most k nonzero decimal places.
    p = min(places, den.bit_length() - 1)
    q = _round_div(num * 10**p, den)
    if q == 0:
        return "", -places
    s = str(q)
    return s.rstrip("0"), len(s) - p


def _significant_digits(a, count):
    """Correctly rounded `count` significant digits."""
    if a == 0:
        return "0", 1
    num, den = a.as_integer_ratio()
    # A double never has more than 767 significant digits.
    count = min(count, 800)
    e = len(str(num)) - len(str(den))
    # Ensure 10**e <= a < 10**(e+1)
    if (num < den * 10**e) if e >= 0 else (num * 10**-e < den):
        e -= 1
    shift = count - 1 - e
    if shift >= 0:
        q = _round_div(num * 10**shift, den)
    else:
        q = _round_div(num, den * 10**-shift)
    s = str(q)
    decpt = e + 1 + (len(s) - count)
    return s.rstrip("0"), decpt


def _convert(x, code, precision, alt, add_dot_0, no_neg_0):
    """Mimic PyOS_double_to_string. Returns (negative, body)."""
    upper = code in ("E", "F", "G")
    code = code.lower()
    negative = math.copysign(1.0, x) < 0

    if math.isnan(x):
        return False, "NAN" if upper else "nan"
    if math.isinf(x):
        return negative, "INF" if upper else "inf"

    a = abs(x)
    if code == "e":
        precision += 1
        digits, decpt = _significant_digits(a, precision)
    elif code == "f":
        digits, decpt = _fixed_digits(a, precision)
    elif code == "g":
        if precision == 0:
            precision = 1
        digits, decpt = _significant_digits(a, precision)
    else:
        digits, decpt = _shortest_digits(a)

    if no_neg_0 and negative and digits in ("", "0"):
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

    vstart = decpt - 1 if decpt <= 0 else 0
    if not use_exp and add_dot_0:
        vend = vend if vend > decpt else decpt + 1
    else:
        vend = max(vend, decpt)

    n = len(digits)
    if decpt <= 0:
        body = ("0" * (decpt - vstart) + "." + "0" * (-decpt)
                + digits + "0" * (vend - n))
    elif decpt <= n:
        body = digits[:decpt] + "." + digits[decpt:] + "0" * (vend - n)
    else:
        body = digits + "0" * (decpt - n) + "." + "0" * (vend - decpt)

    if body.endswith(".") and not alt:
        body = body[:-1]

    if use_exp:
        body += ("E" if upper else "e") + ("-" if exp < 0 else "+")
        body += str(abs(exp)).rjust(2, "0")

    return negative, body


def _group(digits, min_width, sep):
    if not sep:
        return "0" * (min_width - len(digits)) + digits
    parts = []
    remaining = len(digits)
    while True:
        length = min(3, max(remaining, min_width, 1))
        zeros = max(0, length - remaining)
        chars = max(0, min(remaining, length))
        parts.append("0" * zeros + digits[remaining - chars:remaining])
        remaining -= chars
        min_width -= length
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return sep.join(reversed(parts))


def ffmt(x: float, spec: str) -> str:
    if spec == "":
        return str(float(x))

    (fill, align, sign, no_neg_0, alt, width,
     sep, precision, ftype) = _parse(spec)

    if precision > _INT_MAX:
        raise ValueError("precision too big")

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
        x = x * 100
        percent = True

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    negative, body = _convert(x, code, precision, alt, add_dot_0, no_neg_0)
    if percent:
        body += "%"

    i = 0
    while i < len(body) and body[i] in "0123456789":
        i += 1
    int_digits, rest = body[:i], body[i:]

    if negative:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""

    other = len(sign_char) + len(rest)
    min_width = width - other if fill == "0" and align == "=" else 0
    grouped = _group(int_digits, min_width, sep) if int_digits else ""

    padding = max(0, width - other - len(grouped))
    number = grouped + rest

    if align == "<":
        return sign_char + number + fill * padding
    if align == ">":
        return fill * padding + sign_char + number
    if align == "=":
        return sign_char + fill * padding + number
    left = padding // 2
    return fill * left + sign_char + number + fill * (padding - left)
