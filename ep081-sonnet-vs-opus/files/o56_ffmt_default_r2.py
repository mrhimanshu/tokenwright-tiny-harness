import math

_SSIZE_MAX = 2 ** 63 - 1
_INT_MAX = 2 ** 31 - 1
# No finite double has more than 1074 fractional or 767 significant digits,
# so anything past this many digits is just zero padding.
_CAP = 1100


def _get_integer(spec, pos):
    """Return (value or -1 if absent, new position)."""
    start = pos
    acc = 0
    while pos < len(spec) and spec[pos].isdecimal():
        acc = acc * 10 + int(spec[pos])
        if acc > _SSIZE_MAX:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (acc if pos > start else -1), pos


def _round_div(n, d):
    """Round n/d to the nearest integer, ties to even."""
    q, r = divmod(n, d)
    r *= 2
    if r > d or (r == d and q & 1):
        q += 1
    return q


def _sig_digits(x, p):
    """Digits (no trailing zeros) and decimal point position of x >= 0,
    correctly rounded to p significant digits."""
    if x == 0:
        return "0", 1
    p = min(p, _CAP)
    n, d = x.as_integer_ratio()
    e = _repr_digits(x)[1] - 1

    def at_least(k):  # x >= 10**k
        if k >= 0:
            return n >= d * 10 ** k
        return n * 10 ** (-k) >= d

    while not at_least(e):
        e -= 1
    while at_least(e + 1):
        e += 1
    shift = p - 1 - e
    if shift >= 0:
        q = _round_div(n * 10 ** shift, d)
    else:
        q = _round_div(n, d * 10 ** (-shift))
    if q == 10 ** p:
        q //= 10
        e += 1
    return str(q).rstrip("0"), e + 1


def _repr_digits(x):
    """Shortest round-trip digits and decimal point position of x >= 0."""
    if x == 0:
        return "0", 1
    mant, _, exp = repr(x).partition("e")
    ip, _, fp = mant.partition(".")
    decpt = len(ip) + (int(exp) if exp else 0)
    digits = ip + fp
    stripped = digits.lstrip("0")
    decpt -= len(digits) - len(stripped)
    return stripped.rstrip("0"), decpt


def _double_to_string(x, code, precision, alt, dot0, noneg0):
    """Return (is_negative, body) for x."""
    upper = code in ("E", "F", "G")
    code = code.lower()

    if math.isnan(x):
        return False, ("NAN" if upper else "nan")
    neg = math.copysign(1.0, x) < 0
    if math.isinf(x):
        return neg, ("INF" if upper else "inf")
    x = abs(x)

    if code == "f":
        p = min(precision, _CAP)
        n, d = x.as_integer_ratio()
        q = _round_div(n * 10 ** p, d)
        if noneg0 and q == 0:
            neg = False
        s = str(q).zfill(p + 1)
        cut = len(s) - p
        body = s[:cut]
        if precision > 0 or alt:
            body += "." + s[cut:] + "0" * (precision - p)
        return neg, body

    if noneg0 and x == 0:
        neg = False

    use_exp = False
    if code == "e":
        digits, decpt = _sig_digits(x, precision + 1)
        vend = precision + 1
        use_exp = True
    elif code == "g":
        if precision == 0:
            precision = 1
        digits, decpt = _sig_digits(x, precision)
        vend = precision if alt else len(digits)
        use_exp = decpt <= -4 or decpt > precision - (1 if dot0 else 0)
    else:  # 'r'
        digits, decpt = _repr_digits(x)
        vend = len(digits)
        use_exp = decpt <= -4 or decpt > 16

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1
    if dot0 and not use_exp:
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    s = digits.ljust(max(vend, 0), "0")
    if decpt <= 0:
        body = "0." + "0" * (-decpt) + s
    else:
        body = s[:decpt] + "." + s[decpt:]
    if body[-1] == "." and not alt:
        body = body[:-1]
    if use_exp:
        body += ("E" if upper else "e") + ("-" if exp < 0 else "+")
        body += str(abs(exp)).zfill(2)
    return neg, body


def _group(digits, min_width, sep):
    """Insert separators every 3 digits, zero-filling to min_width."""
    if not sep:
        return digits.zfill(max(min_width, 0))
    groups = []
    remaining = len(digits)
    while True:
        size = min(3, max(remaining, min_width, 1))
        n_chars = min(remaining, size)
        groups.append("0" * (size - n_chars)
                      + digits[remaining - n_chars:remaining])
        remaining -= n_chars
        min_width -= size
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    groups.reverse()
    return sep.join(groups)


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    if spec == "":
        return repr(x)

    # ---- parse the specification ----
    end = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_given = align_given = False
    if end >= 2 and spec[1] in "<>=^":
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif spec[0] in "<>=^":
        align = spec[0]
        align_given = True
        pos = 1

    sign_opt = ""
    if pos < end and spec[pos] in " +-":
        sign_opt = spec[pos]
        pos += 1
    noneg0 = False
    if pos < end and spec[pos] == "z":
        noneg0 = True
        pos += 1
    alt = False
    if pos < end and spec[pos] == "#":
        alt = True
        pos += 1
    if not fill_given and pos < end and spec[pos] == "0":
        fill = "0"
        if not align_given:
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
    if pos < end and spec[pos] == "," and sep == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < end and spec[pos] == ".":
        precision, pos = _get_integer(spec, pos + 1)
        if precision < 0:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    # CPython uses NUL internally to mean "no type given".
    typ = spec[pos] if pos < end else "\0"
    if typ not in "\0eEfFgGn%":
        raise ValueError("Unknown format code " + repr(typ)
                         + " for object of type 'float'")
    if sep and typ == "n":
        raise ValueError("Cannot specify " + repr(sep) + " with 'n'.")
    if precision > _INT_MAX:
        raise ValueError("precision too big")

    # ---- convert the number ----
    code = typ
    dot0 = False
    default_precision = 6
    suffix = ""
    if typ == "\0":
        code = "r"
        dot0 = True
        default_precision = 0
    elif typ == "n":
        code = "g"
    elif typ == "%":
        code = "f"
        x *= 100.0
        suffix = "%"
    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    neg, body = _double_to_string(x, code, precision, alt, dot0, noneg0)
    body += suffix

    # ---- lay it out ----
    if neg:
        sign = "-"
    elif sign_opt in ("+", " "):
        sign = sign_opt
    else:
        sign = ""

    i = 0
    while i < len(body) and body[i] in "0123456789":
        i += 1
    digits, rest = body[:i], body[i:]

    if digits:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign) - len(rest)
        digits = _group(digits, min_width, sep)

    number = digits + rest
    pad = width - len(sign) - len(number)
    if pad <= 0:
        return sign + number
    if align == "<":
        return sign + number + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + sign + number + fill * (pad - left)
    if align == "=":
        return sign + fill * pad + number
    return fill * pad + sign + number
