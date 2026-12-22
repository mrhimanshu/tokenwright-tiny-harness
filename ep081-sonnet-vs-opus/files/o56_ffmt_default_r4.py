import math

_SSIZE_MAX = 2 ** 63 - 1
_INT_MAX = 2 ** 31 - 1
# Every finite double has at most 1074 fractional digits and fewer than 800
# significant digits, so computing more digits than this only yields zeros.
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


def _parse(spec):
    end = len(spec)
    pos = 0
    fill = " "
    align = ">"
    sign = ""
    fill_given = align_given = False
    no_neg_0 = alt = False

    if end >= 2 and spec[1] in "<>=^":
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif end >= 1 and spec[0] in "<>=^":
        align = spec[0]
        align_given = True
        pos = 1

    if pos < end and spec[pos] in " +-":
        sign = spec[pos]
        pos += 1
    if pos < end and spec[pos] == "z":
        no_neg_0 = True
        pos += 1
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
    typ = spec[pos] if pos < end else "\0"

    if typ not in "\0eEfFgGn%":
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and typ == "n":
        raise ValueError("Cannot specify '" + sep + "' with 'n'.")
    if precision > _INT_MAX:
        raise ValueError("precision too big")
    return fill, align, sign, no_neg_0, alt, width, sep, precision, typ


def _round_div(n, d):
    """n / d rounded to the nearest integer, ties to even."""
    q, r = divmod(n, d)
    r *= 2
    if r > d or (r == d and q & 1):
        q += 1
    return q


# The digit generators return (digits, decpt), meaning 0.digits * 10**decpt,
# with trailing zeros stripped. The argument is finite and non-negative.

def _digits_fixed(a, precision):
    if a == 0:
        return "0", 1
    p = min(precision, _CAP)
    n, d = a.as_integer_ratio()
    q = _round_div(n * 10 ** p, d)
    if q == 0:
        return "", -p
    s = str(q)
    return s.rstrip("0"), len(s) - p


def _digits_sig(a, nsig):
    if a == 0:
        return "0", 1
    nsig = min(nsig, _CAP)
    n, d = a.as_integer_ratio()

    def at_least_pow10(k):
        if k >= 0:
            return n >= d * 10 ** k
        return n * 10 ** (-k) >= d

    k = math.floor(math.log10(a))
    while not at_least_pow10(k):
        k -= 1
    while at_least_pow10(k + 1):
        k += 1

    scale = nsig - 1 - k
    if scale >= 0:
        q = _round_div(n * 10 ** scale, d)
    else:
        q = _round_div(n, d * 10 ** (-scale))
    s = str(q)
    if len(s) > nsig:  # rounded up to the next power of ten
        k += 1
    return s.rstrip("0"), k + 1


def _digits_repr(a):
    if a == 0:
        return "0", 1
    mant, _, exp = repr(a).partition("e")
    ip, _, fp = mant.partition(".")
    decpt = len(ip) + (int(exp) if exp else 0)
    s = ip + fp
    stripped = s.lstrip("0")
    decpt -= len(s) - len(stripped)
    return stripped.rstrip("0"), decpt


def _convert(x, code, precision, alt, add_dot_0, no_neg_0):
    """Return (negative, integer digits, has_decimal, remainder)."""
    if math.isnan(x):
        return False, "", False, "nan"
    negative = math.copysign(1.0, x) < 0
    if math.isinf(x):
        return negative, "", False, "inf"

    a = abs(x)
    use_exp = False
    if code == "e":
        precision += 1
        digits, decpt = _digits_sig(a, precision)
        use_exp = True
        vend = precision
    elif code == "f":
        digits, decpt = _digits_fixed(a, precision)
        vend = decpt + precision
    elif code == "g":
        if precision == 0:
            precision = 1
        digits, decpt = _digits_sig(a, precision)
        use_exp = decpt <= -4 or decpt > precision - (1 if add_dot_0 else 0)
        vend = precision if alt else len(digits)
    else:  # repr
        digits, decpt = _digits_repr(a)
        use_exp = decpt <= -4 or decpt > 16
        vend = len(digits)

    if no_neg_0 and digits in ("", "0"):
        negative = False

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1
    if add_dot_0 and not use_exp:
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    body = digits + "0" * (vend - len(digits))
    if decpt <= 0:
        int_part = "0"
        frac = "0" * (-decpt) + body
    else:
        int_part = body[:decpt]
        frac = body[decpt:]

    has_decimal = bool(frac) or alt
    remainder = frac
    if use_exp:
        remainder += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).zfill(2)
    return negative, int_part, has_decimal, remainder


def _group(digits, sep, min_width):
    """Insert separators and zero-pad to at least min_width characters."""
    if not sep:
        return digits.zfill(max(min_width, 0))
    if min_width > 0:
        # Fewest digits whose grouped form reaches min_width; the result
        # never starts with a separator.
        k, r = divmod(min_width, 4)
        digits = digits.zfill(3 * k + max(r, 1))
    first = len(digits) % 3
    parts = [digits[:first]] if first else []
    parts.extend(digits[i:i + 3] for i in range(first, len(digits), 3))
    return sep.join(parts)


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    (fill, align, sign_opt, no_neg_0, alt,
     width, sep, precision, typ) = _parse(spec)

    upper = typ in "EFG"
    code = typ.lower()
    add_dot_0 = False
    percent = False
    default_precision = 6
    if code == "\0":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    elif code == "n":
        code = "g"
    elif code == "%":
        code = "f"
        x *= 100.0
        percent = True

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    negative, int_part, has_decimal, remainder = _convert(
        x, code, precision, alt, add_dot_0, no_neg_0)
    if upper:
        remainder = remainder.upper()
    if percent:
        remainder += "%"

    if negative:
        sign = "-"
    elif sign_opt in ("+", " "):
        sign = sign_opt
    else:
        sign = ""

    tail = ("." if has_decimal else "") + remainder

    if int_part:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign) - len(tail)
        int_part = _group(int_part, sep, min_width)

    number = int_part + tail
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
