import math
import sys

_ALIGN = ("<", ">", "=", "^")
# A double has fewer than 1100 significant or fractional decimal digits,
# so any digits requested beyond this are zeros.
_CAP = 1100


def _parse(spec):
    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_given = align_given = False

    if n >= 2 and spec[1] in _ALIGN:
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGN:
        align = spec[0]
        align_given = True
        pos = 1

    sign = ""
    if pos < n and spec[pos] in ("+", "-", " "):
        sign = spec[pos]
        pos += 1
    no_neg_zero = False
    if pos < n and spec[pos] == "z":
        no_neg_zero = True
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

    def integer(pos):
        value = 0
        start = pos
        while pos < n and spec[pos].isdecimal():
            value = value * 10 + int(spec[pos])
            if value > sys.maxsize:
                raise ValueError("Too many decimal digits in format string")
            pos += 1
        return value, pos, pos - start

    width, pos, count = integer(pos)
    if not count:
        width = -1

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
        pos += 1
        precision, pos, count = integer(pos)
        if not count:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = spec[pos] if pos < n else ""

    if typ not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and typ == "n":
        raise ValueError("Cannot specify a separator with 'n'")

    return fill, align, sign, no_neg_zero, alt, width, sep, precision, typ


def _div_half_even(num, den):
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and q & 1):
        q += 1
    return q


def _shortest(x):
    s = repr(x)
    mantissa, _, exp = s.partition("e")
    exp = int(exp) if exp else 0
    ip, _, fp = mantissa.partition(".")
    raw = ip + fp
    stripped = raw.lstrip("0")
    decpt = len(ip) + exp - (len(raw) - len(stripped))
    digits = stripped.rstrip("0")
    if not digits:
        return "0", 1
    return digits, decpt


def _significant(x, k):
    if x == 0:
        return "0", 1
    num, den = x.as_integer_ratio()

    e = len(str(num)) - len(str(den))
    if e >= 0:
        if num < den * 10 ** e:
            e -= 1
    elif num * 10 ** -e < den:
        e -= 1

    shift = k - 1 - e
    if shift >= 0:
        q = _div_half_even(num * 10 ** shift, den)
    else:
        q = _div_half_even(num, den * 10 ** -shift)
    s = str(q)
    if len(s) > k:
        e += 1
    return s.rstrip("0"), e + 1


def _fixed(x, places):
    num, den = x.as_integer_ratio()
    q = _div_half_even(num * 10 ** places, den)
    if q == 0:
        return "0", 1
    s = str(q)
    return s.rstrip("0"), len(s) - places


def _convert(x, code, precision, alt, add_dot_0):
    """Format a finite non-negative float. Return (text, is_zero)."""
    if code == "r":
        digits, decpt = _shortest(x)
    elif code == "e":
        precision += 1
        digits, decpt = _significant(x, min(precision, _CAP))
    elif code == "f":
        digits, decpt = _fixed(x, min(precision, _CAP))
    else:
        if precision == 0:
            precision = 1
        digits, decpt = _significant(x, min(precision, _CAP))

    is_zero = digits.strip("0") == ""
    vend = len(digits)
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

    if not use_exp and add_dot_0:
        if decpt >= vend:
            vend = decpt + 1
    elif decpt >= vend:
        vend = decpt

    if decpt <= 0:
        int_part = "0"
        frac = "0" * -decpt + digits
    else:
        int_part = digits[:decpt] + "0" * (decpt - len(digits))
        frac = digits[decpt:]
    frac += "0" * (vend - decpt - len(frac))

    text = int_part
    if frac or alt:
        text += "." + frac
    if use_exp:
        text += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).rjust(2, "0")
    return text, is_zero


def _group(digits, min_width, sep):
    if not sep:
        return "0" * (min_width - len(digits)) + digits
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
    if not spec:
        return repr(float(x))
    fill, align, sign, no_neg_zero, alt, width, sep, precision, typ = _parse(spec)

    if precision > 2147483647:
        raise ValueError("precision too big")

    x = float(x)
    code = typ
    add_dot_0 = False
    default_precision = 6
    percent = False
    if typ == "":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    elif typ == "n":
        code = "g"
    elif typ == "%":
        code = "f"
        x *= 100
        percent = True

    if precision < 0:
        precision = default_precision
    elif code == "r":
        code = "g"

    upper = code in ("E", "F", "G")
    code = code.lower()

    negative = math.copysign(1.0, x) < 0
    if math.isnan(x):
        body = "nan"
        negative = False
    elif math.isinf(x):
        body = "inf"
    else:
        body, is_zero = _convert(abs(x), code, precision, alt, add_dot_0)
        if no_neg_zero and is_zero:
            negative = False
    if upper:
        body = body.upper()
    if percent:
        body += "%"

    end = 0
    while end < len(body) and body[end] in "0123456789":
        end += 1
    int_digits, rest = body[:end], body[end:]

    if negative:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""

    if int_digits:
        min_width = 0
        if fill == "0" and align == "=":
            min_width = width - len(sign_char) - len(rest)
        int_digits = _group(int_digits, min_width, sep)

    number = int_digits + rest
    padding = max(0, width - len(sign_char) - len(number))
    if align == "<":
        return sign_char + number + fill * padding
    if align == "=":
        return sign_char + fill * padding + number
    if align == "^":
        left = padding // 2
        return fill * left + sign_char + number + fill * (padding - left)
    return fill * padding + sign_char + number
