"""Pure reimplementation of format(float, spec) as in CPython 3.11."""
import math
import sys

_ALIGN = ("<", ">", "=", "^")
_INT_MAX = 2**31 - 1
# No double has more significant or fractional digits than this.
_DIGIT_CAP = 1100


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
    pos = 0
    end = len(spec)
    fill, align, sign = " ", ">", ""
    fill_given = align_given = False
    no_neg_zero = alt = False
    sep = ""

    def peek():
        return spec[pos] if pos < end else ""

    if end >= 2 and spec[1] in _ALIGN:
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif end >= 1 and spec[0] in _ALIGN:
        align = spec[0]
        align_given = True
        pos = 1
    if peek() in ("+", "-", " "):
        sign = peek()
        pos += 1
    if peek() == "z":
        no_neg_zero = True
        pos += 1
    if peek() == "#":
        alt = True
        pos += 1
    if not fill_given and peek() == "0":
        fill = "0"
        if not align_given:
            align = "="
        pos += 1
    width, pos = _read_int(spec, pos)
    if peek() == ",":
        sep = ","
        pos += 1
    if peek() == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if peek() == "," and sep == "_":
        raise ValueError("Cannot specify both ',' and '_'.")
    precision = -1
    if peek() == ".":
        pos += 1
        precision, pos = _read_int(spec, pos)
        if precision == -1:
            raise ValueError("Format specifier missing precision")
    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    ftype = peek()
    if ftype not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and ftype == "n":
        raise ValueError("Cannot specify a grouping with 'n'")
    return fill, align, sign, no_neg_zero, alt, width, sep, precision, ftype


def _div_half_even(a, b):
    q, r = divmod(a, b)
    if 2 * r > b or (2 * r == b and q & 1):
        q += 1
    return q


def _scaled(num, den, power):
    """Round num/den * 10**power to an integer, half-even."""
    if power >= 0:
        return _div_half_even(num * 10**power, den)
    return _div_half_even(num, den * 10**-power)


def _shortest_digits(v):
    text = repr(v)
    mantissa, _, exponent = text.partition("e")
    intpart, _, frac = mantissa.partition(".")
    raw = intpart + frac
    stripped = raw.lstrip("0")
    decpt = len(intpart) - (len(raw) - len(stripped))
    decpt += int(exponent) if exponent else 0
    return stripped.rstrip("0"), decpt


def _sig_digits(v, n):
    """n significant digits of v > 0."""
    n = min(n, _DIGIT_CAP)
    num, den = v.as_integer_ratio()

    def at_least(k):  # v >= 10**k
        if k >= 0:
            return num >= den * 10**k
        return num * 10**-k >= den

    k = math.floor(math.log10(v))
    while not at_least(k):
        k -= 1
    while at_least(k + 1):
        k += 1
    q = _scaled(num, den, n - 1 - k)
    decpt = k + 1
    if q == 10**n:
        q //= 10
        decpt += 1
    return str(q).rstrip("0"), decpt


def _frac_digits(v, p):
    """Digits of v > 0 rounded to p places after the point."""
    capped = min(p, _DIGIT_CAP)
    num, den = v.as_integer_ratio()
    q = _scaled(num, den, capped)
    if q == 0:
        return "", -p
    s = str(q)
    return s.rstrip("0"), len(s) - capped


def _double_to_string(v, code, precision, alt, add_dot_0, no_neg_zero):
    negative = math.copysign(1.0, v) < 0
    if math.isnan(v):
        return False, "nan"
    if math.isinf(v):
        return negative, "inf"
    a = abs(v)
    if code == "e":
        precision += 1
    elif code == "g" and precision == 0:
        precision = 1

    if a == 0:
        digits, decpt = "0", 1
    elif code == "r":
        digits, decpt = _shortest_digits(a)
    elif code == "f":
        digits, decpt = _frac_digits(a, precision)
    else:
        digits, decpt = _sig_digits(a, precision)

    if no_neg_zero and negative and digits in ("", "0"):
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
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    # Refuse absurd sizes the way an allocation failure would.
    if vend - vstart > 10**8:
        raise MemoryError

    if decpt <= 0:
        out = ("0" * (decpt - vstart) + "." + "0" * -decpt + digits
               + "0" * (vend - len(digits)))
    elif decpt <= len(digits):
        out = (digits[:decpt] + "." + digits[decpt:]
               + "0" * (vend - len(digits)))
    else:
        out = (digits + "0" * (decpt - len(digits)) + "."
               + "0" * (vend - decpt))
    if not alt and out.endswith("."):
        out = out[:-1]
    if use_exp:
        out += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).rjust(2, "0")
    return negative, out


def _group(digits, min_width, sep):
    if not sep:
        return digits.rjust(min_width, "0")
    groups = []
    remaining = len(digits)
    while True:
        size = min(3, max(remaining, min_width, 1))
        zeros = max(0, size - remaining)
        chars = max(0, min(remaining, size))
        groups.append("0" * zeros + digits[remaining - chars:remaining])
        remaining -= chars
        min_width -= size
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return sep.join(reversed(groups))


def ffmt(x: float, spec: str) -> str:
    if spec == "":
        return repr(float(x))
    (fill, align, sign_opt, no_neg_zero, alt,
     width, sep, precision, ftype) = _parse(spec)

    if precision > _INT_MAX:
        raise ValueError("precision too big")

    value = float(x)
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
        value *= 100
        percent = True

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    upper = code in ("E", "F", "G")
    negative, body = _double_to_string(
        value, code.lower(), precision, alt, add_dot_0, no_neg_zero)
    if upper:
        body = body.upper()
    if percent:
        body += "%"

    n = 0
    while n < len(body) and body[n] in "0123456789":
        n += 1
    intpart, rest = body[:n], body[n:]

    if negative:
        sign = "-"
    elif sign_opt in ("+", " "):
        sign = sign_opt
    else:
        sign = ""

    if intpart:
        min_width = width - len(sign) - len(rest) if fill == "0" and align == "=" else 0
        intpart = _group(intpart, min_width, sep)

    padding = max(0, width - len(sign) - len(intpart) - len(rest))
    number = intpart + rest
    if align == "<":
        return sign + number + fill * padding
    if align == "=":
        return sign + fill * padding + number
    if align == "^":
        left = padding // 2
        return fill * left + sign + number + fill * (padding - left)
    return fill * padding + sign + number
