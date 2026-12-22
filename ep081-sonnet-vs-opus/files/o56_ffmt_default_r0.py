import math
import sys
import unicodedata

_INT_MAX = 2147483647


def _parse_int(spec, pos):
    """Return (value, new_pos); value is -1 when no digits were consumed."""
    start = pos
    acc = 0
    while pos < len(spec):
        d = unicodedata.decimal(spec[pos], -1)
        if d < 0:
            break
        acc = acc * 10 + int(d)
        if acc > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    if pos == start:
        return -1, pos
    return acc, pos


def _parse_spec(spec):
    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_given = align_given = False

    if n >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        align = spec[1]
        fill_given = align_given = True
        pos = 2
    elif n >= 1 and spec[0] in "<>=^":
        align = spec[0]
        align_given = True
        pos = 1

    sign = ""
    if pos < n and spec[pos] in "+- ":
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

    if not fill_given and pos < n and spec[pos] == "0":
        fill = "0"
        if not align_given:
            align = "="
        pos += 1

    width, pos = _parse_int(spec, pos)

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
        precision, pos = _parse_int(spec, pos + 1)
        if precision < 0:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = ""
    if pos < n:
        typ = spec[pos]
        if typ == "\0":  # CPython's internal marker for "no type"
            typ = ""
        elif typ not in "eEfFgGn%":
            raise ValueError(
                "Unknown format code " + repr(typ)
                + " for object of type 'float'")
    if sep and typ == "n":
        raise ValueError("Cannot specify " + repr(sep) + " with 'n'.")
    if precision > _INT_MAX:
        raise ValueError("precision too big")

    return fill, align, sign, no_neg_0, alt, width, sep, precision, typ


def _round_div(num, den):
    """num/den rounded to the nearest integer, ties to even."""
    q, r = divmod(num, den)
    r *= 2
    if r > den or (r == den and q & 1):
        q += 1
    return q


# Each digit generator takes a finite a >= 0 and returns (digits, decpt),
# meaning 0.DIGITS * 10**decpt, with trailing zeros stripped.

def _digits_significant(a, nd):
    if a == 0:
        return "0", 1
    nd = min(nd, 800)  # doubles have at most 767 significant digits
    num, den = a.as_integer_ratio()
    k = math.floor(math.log10(a)) + 1

    def at_least_pow10(e):  # a >= 10**e ?
        if e >= 0:
            return num >= den * 10 ** e
        return num * 10 ** (-e) >= den

    while at_least_pow10(k):
        k += 1
    while not at_least_pow10(k - 1):
        k -= 1

    shift = nd - k
    if shift >= 0:
        q = _round_div(num * 10 ** shift, den)
    else:
        q = _round_div(num, den * 10 ** (-shift))
    if q == 10 ** nd:
        q //= 10
        k += 1
        if q == 0:
            q = 1
    return str(q).rstrip("0"), k


def _digits_fixed(a, precision):
    p = min(precision, 1100)  # doubles have at most 1074 decimals
    num, den = a.as_integer_ratio()
    q = _round_div(num * 10 ** p, den)
    if q == 0:
        return "0", 1
    s = str(q)
    return s.rstrip("0"), len(s) - p


def _digits_repr(a):
    if a == 0:
        return "0", 1
    mant, _, exp = repr(a).partition("e")
    ip, _, fp = mant.partition(".")
    alld = ip + fp
    stripped = alld.lstrip("0")
    decpt = len(ip) + (int(exp) if exp else 0) - (len(alld) - len(stripped))
    return stripped.rstrip("0"), decpt


def _convert(x, code, precision, alt, no_neg_0, add_dot_0):
    """Return (negative, integer_digits, rest)."""
    if math.isnan(x):
        return False, "", "nan"
    neg = math.copysign(1.0, x) < 0
    if math.isinf(x):
        return neg, "", "inf"

    a = abs(x)
    use_exp = False
    if code == "e":
        digits, decpt = _digits_significant(a, precision + 1)
        use_exp = True
        end = precision + 1
    elif code == "f":
        digits, decpt = _digits_fixed(a, precision)
        end = decpt + precision
    elif code == "g":
        if precision == 0:
            precision = 1
        digits, decpt = _digits_significant(a, precision)
        if decpt <= -4 or decpt > precision - (1 if add_dot_0 else 0):
            use_exp = True
        end = precision if alt else len(digits)
    else:  # repr style
        digits, decpt = _digits_repr(a)
        if decpt <= -4 or decpt > 16:
            use_exp = True
        end = len(digits)

    if no_neg_0 and digits == "0":
        neg = False

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1

    start = decpt - 1 if decpt <= 0 else 0
    if add_dot_0 and not use_exp:
        end = max(end, decpt + 1)
    else:
        end = max(end, decpt)

    s = ("0" * (-start) + digits).ljust(end - start, "0")
    split = decpt - start
    int_part = s[:split]
    frac = s[split:]
    rest = "." + frac if (frac or alt) else ""
    if use_exp:
        rest += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).zfill(2)
    return neg, int_part, rest


def _group(digits, min_width, sep):
    """Insert separators every 3 digits, zero-filling to min_width."""
    if not sep:
        return digits.rjust(max(min_width, 1), "0")
    groups = []
    remaining = len(digits)
    while True:
        size = min(3, max(remaining, min_width, 1))
        take = min(remaining, size)
        chunk = digits[remaining - take:remaining]
        groups.append("0" * (size - take) + chunk)
        remaining -= take
        min_width -= size
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1  # room for the separator
    groups.reverse()
    return sep.join(groups)


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    (fill, align, sign_opt, no_neg_0, alt,
     width, sep, precision, typ) = _parse_spec(spec)

    add_dot_0 = False
    suffix = ""
    upper = typ in ("E", "F", "G")
    if typ == "":
        add_dot_0 = True
        if precision < 0:
            code = "r"
            precision = 0
        else:
            code = "g"
    else:
        if typ == "%":
            code = "f"
            x *= 100
            suffix = "%"
        elif typ == "n":
            code = "g"
        else:
            code = typ.lower()
        if precision < 0:
            precision = 6

    neg, int_part, rest = _convert(
        x, code, precision, alt, no_neg_0, add_dot_0)
    if upper:
        rest = rest.upper()
    rest += suffix

    if neg:
        sign = "-"
    elif sign_opt in ("+", " "):
        sign = sign_opt
    else:
        sign = ""

    if int_part:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign) - len(rest)
        int_part = _group(int_part, min_width, sep)

    body = int_part + rest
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
