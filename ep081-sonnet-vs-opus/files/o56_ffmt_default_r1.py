import math
import sys
import unicodedata

_ALIGN = "<>=^"
_MAX_DIGITS = 1100  # beyond this, every further digit of a double is zero


def _get_integer(spec, pos):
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
    return acc, pos, pos - start


def _div_half_even(n, d):
    q, r = divmod(n, d)
    r *= 2
    if r > d or (r == d and q & 1):
        q += 1
    return q


def _repr_digits(a):
    """Shortest repr digits of a finite a >= 0, as (digits, decpt)."""
    mant, _, exp = float.__repr__(a).partition("e")
    ip, _, fp = mant.partition(".")
    decpt = len(ip) + (int(exp) if exp else 0)
    digits = ip + fp
    stripped = digits.lstrip("0")
    decpt -= len(digits) - len(stripped)
    stripped = stripped.rstrip("0")
    if not stripped:
        return "0", 1
    return stripped, decpt


def _sig_digits(a, p):
    """a >= 0 correctly rounded to p significant digits, zeros stripped."""
    if a == 0:
        return "0", 1
    p = min(p, _MAX_DIGITS)
    n, d = a.as_integer_ratio()

    def at_least(e):  # a >= 10**e ?
        if e >= 0:
            return n >= d * 10 ** e
        return n * 10 ** (-e) >= d

    e = _repr_digits(a)[1] - 1
    while not at_least(e):
        e -= 1
    while at_least(e + 1):
        e += 1
    shift = p - 1 - e
    if shift >= 0:
        q = _div_half_even(n * 10 ** shift, d)
    else:
        q = _div_half_even(n, d * 10 ** (-shift))
    if q >= 10 ** p:
        q //= 10
        e += 1
    return str(q).rstrip("0"), e + 1


def _fixed(a, precision):
    """Return (integer part, fractional part, is_zero)."""
    p = min(precision, _MAX_DIGITS)
    n, d = a.as_integer_ratio()
    q = _div_half_even(n * 10 ** p, d)
    s = str(q).rjust(p + 1, "0")
    cut = len(s) - p
    return s[:cut], s[cut:] + "0" * (precision - p), q == 0


def _convert(val, code, precision, add_dot_0, alt, no_neg_0):
    """Return (negative, integer digits, has_decimal, remainder)."""
    if math.isnan(val):
        return False, "", False, "nan"
    neg = math.copysign(1.0, val) < 0
    if math.isinf(val):
        return neg, "", False, "inf"
    a = abs(val)

    if code == "f":
        ip, frac, is_zero = _fixed(a, precision)
        if no_neg_0 and is_zero:
            neg = False
        return neg, ip, bool(frac) or alt, frac

    use_exp = False
    if code == "e":
        precision += 1
        digits, decpt = _sig_digits(a, precision)
        use_exp = True
        vend = precision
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

    if no_neg_0 and digits == "0":
        neg = False

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1
    if add_dot_0 and not use_exp:
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    if decpt <= 0:
        ip = "0"
        frac = "0" * (-decpt) + digits
    else:
        ip = digits[:decpt].ljust(decpt, "0")
        frac = digits[decpt:]
    frac = frac.ljust(vend - decpt, "0")

    has_decimal = bool(frac) or alt
    rest = frac
    if use_exp:
        rest += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).rjust(2, "0")
    return neg, ip, has_decimal, rest


def _group(digits, min_width, sep):
    if not sep:
        return digits.rjust(max(min_width, 0), "0")
    parts = []
    remaining = len(digits)
    while True:
        l = min(3, max(remaining, min_width, 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        parts.append("0" * n_zeros + digits[remaining - n_chars:remaining])
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    parts.reverse()
    return sep.join(parts)


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    if spec == "":
        return float.__repr__(x)

    end = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_specified = align_specified = False

    if end >= 2 and spec[1] in _ALIGN:
        fill = spec[0]
        align = spec[1]
        fill_specified = align_specified = True
        pos = 2
    elif spec[0] in _ALIGN:
        align = spec[0]
        align_specified = True
        pos = 1

    sign_opt = ""
    if pos < end and spec[pos] in "+- ":
        sign_opt = spec[pos]
        pos += 1

    no_neg_0 = False
    if pos < end and spec[pos] == "z":
        no_neg_0 = True
        pos += 1

    alt = False
    if pos < end and spec[pos] == "#":
        alt = True
        pos += 1

    if not fill_specified and pos < end and spec[pos] == "0":
        fill = "0"
        if not align_specified:
            align = "="
        pos += 1

    width, pos, consumed = _get_integer(spec, pos)
    if consumed == 0:
        width = -1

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
        pos += 1
        precision, pos, consumed = _get_integer(spec, pos)
        if consumed == 0:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = spec[pos] if pos < end else "\0"

    if typ not in "\0eEfFgGn%":
        raise ValueError(
            "Unknown format code " + repr(typ) + " for object of type 'float'")
    if sep and typ == "n":
        raise ValueError("Cannot specify " + repr(sep) + " with 'n'.")
    if precision > 2147483647:
        raise ValueError("precision too big")

    upper = typ in "EFG"
    add_dot_0 = False
    default_precision = 6
    suffix = ""
    if typ == "\0":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    elif typ == "n":
        code = "g"
    elif typ == "%":
        code = "f"
        x = x * 100
        suffix = "%"
    else:
        code = typ.lower()

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    neg, digits, has_decimal, rest = _convert(
        x, code, precision, add_dot_0, alt, no_neg_0)
    if upper:
        rest = rest.upper()
    tail = ("." if has_decimal else "") + rest + suffix

    if neg:
        sign = "-"
    elif sign_opt in ("+", " "):
        sign = sign_opt
    else:
        sign = ""

    non_digit = len(sign) + len(tail)
    min_width = width - non_digit if fill == "0" and align == "=" else 0
    grouped = _group(digits, min_width, sep) if digits else ""

    pad = width - (non_digit + len(grouped))
    body = grouped + tail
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
