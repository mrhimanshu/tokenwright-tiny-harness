import math
import sys
import unicodedata

_INT_MAX = 2147483647
# Every finite double has at most 1074 fractional digits and fewer than 800
# significant digits, so beyond this cap all further digits are zeros.
_DIGIT_CAP = 1100


def _get_integer(spec, pos):
    """Return (value, new_pos); value is -1 if no digits were found."""
    start = pos
    value = 0
    while pos < len(spec):
        d = unicodedata.decimal(spec[pos], -1)
        if d < 0:
            break
        value = value * 10 + int(d)
        if value > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    if pos == start:
        return -1, pos
    return value, pos


def _parse(spec):
    end = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_given = align_given = False

    if end >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        align = spec[1]
        fill_given = align_given = True
        pos = 2
    elif end >= 1 and spec[0] in "<>=^":
        align = spec[0]
        align_given = True
        pos = 1

    sign = ""
    if pos < end and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1

    no_neg_0 = False
    if pos < end and spec[pos] == "z":
        no_neg_0 = True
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
    typ = spec[pos] if pos < end else "\0"

    if typ not in "\0eEfFgGn%":
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and typ == "n":
        raise ValueError("Cannot specify '" + sep + "' with 'n'.")
    if precision > _INT_MAX:
        raise ValueError("precision too big")

    return fill, align, sign, no_neg_0, alt, width, sep, precision, typ


def _round_div(a, b):
    """a / b rounded to the nearest integer, ties to even."""
    q, r = divmod(a, b)
    r *= 2
    if r > b or (r == b and q & 1):
        q += 1
    return q


def _repr_digits(v):
    """Shortest round-trip digits: value = 0.DIGITS * 10**decpt (v > 0)."""
    mant, _, exp = repr(v).partition("e")
    ip, _, fp = mant.partition(".")
    decpt = len(ip) + (int(exp) if exp else 0)
    digits = ip + fp
    stripped = digits.lstrip("0")
    decpt -= len(digits) - len(stripped)
    return stripped.rstrip("0"), decpt


def _fixed_digits(v, nfrac):
    """Digits of v > 0 rounded to nfrac fractional digits."""
    nfrac = min(nfrac, _DIGIT_CAP)
    a, b = v.as_integer_ratio()
    q = _round_div(a * 10 ** nfrac, b)
    if q == 0:
        return "", -nfrac
    s = str(q)
    return s.rstrip("0"), len(s) - nfrac


def _sig_digits(v, n):
    """Digits of v > 0 rounded to n >= 1 significant digits."""
    n = min(n, _DIGIT_CAP)
    a, b = v.as_integer_ratio()

    def at_least_pow10(k):
        if k >= 0:
            return a >= b * 10 ** k
        return a * 10 ** (-k) >= b

    e = _repr_digits(v)[1]
    # Want 10**(e-1) <= v < 10**e exactly.
    while not at_least_pow10(e - 1):
        e -= 1
    while at_least_pow10(e):
        e += 1

    shift = n - e
    if shift >= 0:
        q = _round_div(a * 10 ** shift, b)
    else:
        q = _round_div(a, b * 10 ** (-shift))
    if q >= 10 ** n:
        q //= 10
        e += 1
    return str(q).rstrip("0"), e


def _double_to_parts(val, code, precision, alt, no_neg_0, add_dot_0):
    """Return (negative, integer_digits, remainder).

    code is one of 'e', 'f', 'g', 'r'.  The remainder includes the decimal
    point, if any, and the exponent.  inf/nan go wholly in the remainder.
    """
    if math.isnan(val):
        return False, "", "nan"
    neg = math.copysign(1.0, val) < 0
    if math.isinf(val):
        return neg, "", "inf"

    v = abs(val)
    if code == "e":
        precision += 1
    elif code == "g" and precision == 0:
        precision = 1

    if v == 0.0:
        digits, decpt = "0", 1
    elif code == "r":
        digits, decpt = _repr_digits(v)
    elif code == "f":
        digits, decpt = _fixed_digits(v, precision)
    else:
        digits, decpt = _sig_digits(v, precision)

    if no_neg_0 and digits in ("", "0"):
        neg = False

    use_exp = False
    vend = len(digits)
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

    vstart = decpt - 1 if decpt <= 0 else 0
    if not use_exp and add_dot_0:
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    s = "0" * (-vstart) + digits
    s += "0" * (vend - vstart - len(s))
    cut = decpt - vstart
    int_part = s[:cut]
    frac = s[cut:]

    rest = "." + frac if (frac or alt) else ""
    if use_exp:
        rest += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).rjust(2, "0")
    return neg, int_part, rest


def _group(digits, min_width, sep):
    """Insert separators, zero-extending to at least min_width characters."""
    if not sep:
        return digits.rjust(max(min_width, 0), "0")
    groups = []
    remaining = len(digits)
    while True:
        n = min(3, max(remaining, min_width, 1))
        n_chars = max(0, min(remaining, n))
        groups.append("0" * (n - n_chars)
                      + digits[remaining - n_chars:remaining])
        remaining -= n_chars
        min_width -= n
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    groups.reverse()
    return sep.join(groups)


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    if spec == "":
        return repr(x)

    (fill, align, sign, no_neg_0, alt, width, sep,
     precision, typ) = _parse(spec)

    upper = typ in "EFG"
    add_dot_0 = False
    default_precision = 6
    pct = False

    if typ == "\0":
        code = "r"
        add_dot_0 = True
        default_precision = 0
    elif typ == "n":
        code = "g"
    elif typ == "%":
        code = "f"
        x = x * 100.0
        pct = True
    else:
        code = typ.lower()

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    neg, int_part, rest = _double_to_parts(
        x, code, precision, alt, no_neg_0, add_dot_0)
    if upper:
        rest = rest.upper()
    if pct:
        rest += "%"

    if neg:
        sign_str = "-"
    elif sign == "+" or sign == " ":
        sign_str = sign
    else:
        sign_str = ""

    if int_part:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign_str) - len(rest)
        int_part = _group(int_part, min_width, sep)

    body = int_part + rest
    pad = width - len(sign_str) - len(body)
    if pad <= 0:
        return sign_str + body
    if align == "<":
        return sign_str + body + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + sign_str + body + fill * (pad - left)
    if align == "=":
        return sign_str + fill * pad + body
    return fill * pad + sign_str + body
