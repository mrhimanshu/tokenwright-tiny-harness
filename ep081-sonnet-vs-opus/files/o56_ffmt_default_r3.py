import math

_SSIZE_MAX = 2 ** 63 - 1
_INT_MAX = 2 ** 31 - 1


def _get_integer(spec, pos):
    """Return (value or -1 if absent, new position)."""
    start = pos
    acc = 0
    n = len(spec)
    while pos < n and spec[pos].isdecimal():
        acc = acc * 10 + int(spec[pos])
        if acc > _SSIZE_MAX:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    if pos == start:
        return -1, pos
    return acc, pos


def _parse(spec):
    pos = 0
    n = len(spec)
    fill = " "
    align = ">"
    fill_given = align_given = False
    sign = ""
    no_neg_0 = alt = False

    if n >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        align = spec[1]
        fill_given = align_given = True
        pos = 2
    elif n >= 1 and spec[0] in "<>=^":
        align = spec[0]
        align_given = True
        pos = 1

    if pos < n and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1
    if pos < n and spec[pos] == "z":
        no_neg_0 = True
        pos += 1
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1
    if not fill_given and pos < n and spec[pos] == "0":
        fill = "0"
        if not align_given:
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
    if pos < n and spec[pos] == "," and sep == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < n and spec[pos] == ".":
        precision, pos = _get_integer(spec, pos + 1)
        if precision < 0:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = "\0"  # CPython's internal marker for "no type"
    if pos < n:
        typ = spec[pos]
    if typ not in "\0eEfFgGn%":
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and typ == "n":
        raise ValueError("Cannot specify '" + sep + "' with 'n'.")
    if precision > _INT_MAX:
        raise ValueError("precision too big")
    return fill, align, sign, no_neg_0, alt, width, sep, precision, typ


def _div_half_even(a, b):
    q, r = divmod(a, b)
    r *= 2
    if r > b or (r == b and q & 1):
        q += 1
    return q


# The digit helpers take a finite a >= 0 and return (digits, decpt), meaning
# 0.digits * 10**decpt, with trailing zeros removed.

def _repr_digits(a):
    if a == 0:
        return "0", 1
    mant, _, exp = repr(a).partition("e")
    ip, _, fp = mant.partition(".")
    digits = ip + fp
    decpt = len(ip) + (int(exp) if exp else 0)
    stripped = digits.lstrip("0")
    decpt -= len(digits) - len(stripped)
    return stripped.rstrip("0"), decpt


def _sig_digits(a, nd):
    if a == 0:
        return "0", 1
    nd = min(nd, 800)  # doubles have at most 767 significant digits
    num, den = a.as_integer_ratio()
    decpt = _repr_digits(a)[1]
    low = 10 ** (nd - 1)
    high = low * 10
    while True:
        s = nd - decpt
        if s >= 0:
            top, bot = num * 10 ** s, den
        else:
            top, bot = num, den * 10 ** (-s)
        if top < bot * low:
            decpt -= 1
        elif top >= bot * high:
            decpt += 1
        else:
            break
    q = _div_half_even(top, bot)
    if q == high:
        q = low
        decpt += 1
    return str(q).rstrip("0"), decpt


def _fixed_digits(a, precision):
    if a == 0:
        return "0", 1
    p = min(precision, 1100)  # doubles have at most 1074 fractional digits
    num, den = a.as_integer_ratio()
    q = _div_half_even(num * 10 ** p, den)
    if q == 0:
        return "", -precision
    s = str(q)
    return s.rstrip("0"), len(s) - p


def _float_to_string(x, code, precision, alt, no_neg_0, add_dot_0):
    """Return (is_negative, unsigned text)."""
    if math.isnan(x):
        return False, "nan"
    neg = math.copysign(1.0, x) < 0
    if math.isinf(x):
        return neg, "inf"
    a = abs(x)

    use_exp = False
    if code == "e":
        precision += 1
        digits, decpt = _sig_digits(a, precision)
        use_exp = True
        vend = precision
    elif code == "f":
        digits, decpt = _fixed_digits(a, precision)
        vend = decpt + precision
    elif code == "g":
        if precision == 0:
            precision = 1
        digits, decpt = _sig_digits(a, precision)
        if decpt <= -4 or decpt > precision - (1 if add_dot_0 else 0):
            use_exp = True
        vend = precision if alt else len(digits)
    else:  # 'r'
        digits, decpt = _repr_digits(a)
        if decpt <= -4 or decpt > 16:
            use_exp = True
        vend = len(digits)

    if no_neg_0 and digits in ("", "0"):
        neg = False

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1
    if add_dot_0 and not use_exp:
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    nd = len(digits)
    if decpt <= 0:
        out = "0." + "0" * (-decpt) + digits + "0" * (vend - nd)
    elif decpt <= nd:
        out = digits[:decpt] + "." + digits[decpt:] + "0" * (vend - nd)
    else:
        out = digits + "0" * (decpt - nd) + "." + "0" * (vend - decpt)

    if out.endswith(".") and not alt:
        out = out[:-1]
    if use_exp:
        out += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).zfill(2)
    return neg, out


def _group(digits, min_width, sep):
    """Insert separators, zero-padding on the left to at least min_width."""
    if not sep:
        return digits.zfill(max(min_width, 0))
    parts = []
    remaining = len(digits)
    while True:
        size = min(3, max(remaining, min_width, 1))
        take = max(0, min(remaining, size))
        parts.append("0" * (size - take) + digits[remaining - take:remaining])
        remaining -= take
        min_width -= size
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    parts.reverse()
    return sep.join(parts)


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    if spec == "":
        return repr(x)
    (fill, align, sign, no_neg_0, alt, width, sep,
     precision, typ) = _parse(spec)

    upper = typ in "EFG"
    code = typ.lower()
    add_dot_0 = False
    default_precision = 6
    suffix = ""
    if code == "\0":
        code = "r"
        add_dot_0 = True
        default_precision = 0
    elif code == "n":
        code = "g"
    elif code == "%":
        code = "f"
        x *= 100.0
        suffix = "%"

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    neg, body = _float_to_string(x, code, precision, alt, no_neg_0, add_dot_0)
    if upper:
        body = body.upper()
    body += suffix

    if neg:
        sign_str = "-"
    elif sign in ("+", " "):
        sign_str = sign
    else:
        sign_str = ""

    # Split the leading integer digits from everything else.
    i = 0
    while i < len(body) and body[i] in "0123456789":
        i += 1
    int_part, rest = body[:i], body[i:]

    if int_part:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign_str) - len(rest)
        int_part = _group(int_part, min_width, sep)

    number = int_part + rest
    pad = width - len(sign_str) - len(number)
    if pad <= 0:
        return sign_str + number
    if align == "<":
        return sign_str + number + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + sign_str + number + fill * (pad - left)
    if align == "=":
        return sign_str + fill * pad + number
    return fill * pad + sign_str + number
