import math
import sys

_ALIGNS = ("<", ">", "=", "^")
# A double's exact decimal expansion has fewer significant digits than this.
_EXACT_LIMIT = 1100


def _read_int(spec, pos):
    start = pos
    value = 0
    while pos < len(spec) and spec[pos].isdecimal():
        value = value * 10 + int(spec[pos])
        if value > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (value if pos > start else -1), pos


def _parse(spec):
    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_given = align_given = False

    if n >= 2 and spec[1] in _ALIGNS:
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGNS:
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

    width, pos = _read_int(spec, pos)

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
        precision, pos = _read_int(spec, pos)
        if precision < 0:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    code = spec[pos] if pos < n else ""

    if code not in ("", "e", "E", "f", "F", "g", "G", "n", "%"):
        raise ValueError("Unknown format code for object of type 'float'")
    if sep and code == "n":
        raise ValueError("Cannot specify a separator with 'n'")

    return fill, align, sign, no_neg_zero, alt, width, sep, precision, code


def _div_half_even(a, b):
    q, r = divmod(a, b)
    if 2 * r > b or (2 * r == b and q & 1):
        q += 1
    return q


def _shortest_digits(x):
    if x == 0:
        return "0", 1
    mantissa, _, exponent = repr(x).partition("e")
    exp = int(exponent) if exponent else 0
    int_part, _, frac_part = mantissa.partition(".")
    raw = int_part + frac_part
    stripped = raw.lstrip("0")
    decpt = len(int_part) + exp - (len(raw) - len(stripped))
    return stripped.rstrip("0"), decpt


def _fixed_digits(x, places):
    if x == 0:
        return "0", 1
    num, den = x.as_integer_ratio()
    used = min(places, _EXACT_LIMIT)
    q = _div_half_even(num * 10 ** used, den)
    if q == 0:
        return "", -places
    s = str(q)
    return s.rstrip("0"), len(s) - used


def _significant_digits(x, count):
    if x == 0:
        return "0", 1
    count = min(count, _EXACT_LIMIT)
    num, den = x.as_integer_ratio()

    def at_least(k):
        # Is x >= 10**k?
        if k >= 0:
            return num >= den * 10 ** k
        return num * 10 ** -k >= den

    k = len(str(num)) - len(str(den))
    while not at_least(k):
        k -= 1
    while at_least(k + 1):
        k += 1

    shift = count - 1 - k
    if shift >= 0:
        q = _div_half_even(num * 10 ** shift, den)
    else:
        q = _div_half_even(num, den * 10 ** -shift)
    if q == 10 ** count:
        q //= 10
        k += 1
    return str(q).rstrip("0"), k + 1


def _convert(x, code, precision, alt, add_dot_0):
    """Format a finite, non-negative float. Returns (text, is_zero)."""
    if code == "r":
        digits, decpt = _shortest_digits(x)
    elif code == "f":
        digits, decpt = _fixed_digits(x, precision)
    elif code == "e":
        precision += 1
        digits, decpt = _significant_digits(x, precision)
    else:
        if precision == 0:
            precision = 1
        digits, decpt = _significant_digits(x, precision)

    is_zero = digits.strip("0") == ""
    use_exp = False
    end = len(digits)

    if code == "e":
        use_exp = True
        end = precision
    elif code == "f":
        end = decpt + precision
    elif code == "g":
        limit = precision - 1 if add_dot_0 else precision
        if decpt <= -4 or decpt > limit:
            use_exp = True
        if alt:
            end = precision
    else:
        if decpt <= -4 or decpt > 16:
            use_exp = True

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1

    start = decpt - 1 if decpt <= 0 else 0
    minimum_end = decpt + 1 if (not use_exp and add_dot_0) else decpt
    if not decpt < end:
        end = minimum_end

    # Virtual digit string covering positions [start, end).
    body = "0" * -start + digits
    body += "0" * (end - start - len(body))
    point = decpt - start
    text = body[:point] + "." + body[point:]
    if not alt and text.endswith("."):
        text = text[:-1]

    if use_exp:
        text += "e" + ("-" if exp < 0 else "+") + str(abs(exp)).rjust(2, "0")
    return text, is_zero


def _group(digits, sep, min_width):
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

    (fill, align, sign, no_neg_zero, alt,
     width, sep, precision, code) = _parse(spec)
    x = float(x)

    if precision > 2147483647:
        raise ValueError("precision too big")

    add_dot_0 = False
    default_precision = 6
    kind = code
    if kind == "":
        add_dot_0 = True
        kind = "r"
        default_precision = 0
    elif kind == "n":
        kind = "g"

    if precision < 0:
        precision = default_precision
    elif kind == "r":
        kind = "g"

    percent = kind == "%"
    if percent:
        kind = "f"
        x *= 100

    upper = kind in ("E", "F", "G")
    kind = kind.lower()

    negative = math.copysign(1.0, x) < 0
    if math.isnan(x):
        negative = False
        text = "nan"
    elif math.isinf(x):
        text = "inf"
    else:
        text, is_zero = _convert(abs(x), kind, precision, alt, add_dot_0)
        if no_neg_zero and is_zero:
            negative = False

    if upper:
        text = text.upper()
    if percent:
        text += "%"

    # Split into the leading integer digits and everything after them.
    i = 0
    while i < len(text) and text[i] in "0123456789":
        i += 1
    int_digits, rest = text[:i], text[i:]

    if negative:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""

    other_len = len(sign_char) + len(rest)
    grouped = ""
    if int_digits:
        min_width = width - other_len if (fill == "0" and align == "=") else 0
        grouped = _group(int_digits, sep, max(min_width, 0))

    padding = max(0, width - other_len - len(grouped))
    number = grouped + rest

    if align == "<":
        return sign_char + number + fill * padding
    if align == "=":
        return sign_char + fill * padding + number
    if align == "^":
        left = padding // 2
        return fill * left + sign_char + number + fill * (padding - left)
    return fill * padding + sign_char + number
