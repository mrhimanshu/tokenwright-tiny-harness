import math
import sys


def _round_div(a, b):
    q, r = divmod(a, b)
    r2 = 2 * r
    if r2 > b or (r2 == b and (q & 1)):
        q += 1
    return q


def _sci_digits(n, d, p):
    """p+1 significant digits of n/d (n>0), correctly rounded half-even.
    Returns (digit string, decimal exponent e) meaning d.ddd * 10**e."""
    x = n / d if d else 0.0
    try:
        e = int(math.floor(math.log10(x)))
    except (ValueError, OverflowError, ZeroDivisionError):
        e = 0

    def ge(k):
        if k < 0:
            return n * 10 ** (-k) >= d
        return n >= d * 10 ** k

    while not ge(e):
        e -= 1
    while ge(e + 1):
        e += 1
    shift = p - e
    if shift >= 0:
        N = _round_div(n * 10 ** shift, d)
    else:
        N = _round_div(n, d * 10 ** (-shift))
    if N >= 10 ** (p + 1):
        N //= 10
        e += 1
    return str(N), e


def _repr_digits(ax):
    """Shortest repr digits: (digits stripped, decpt) for positive/zero finite ax."""
    if ax == 0:
        return "0", 1
    s = repr(ax)
    if "e" in s:
        mant, ex = s.split("e")
        ex = int(ex)
    else:
        mant, ex = s, 0
    if "." in mant:
        ip, fp = mant.split(".")
    else:
        ip, fp = mant, ""
    digits = ip + fp
    decpt = len(ip) + ex
    stripped = digits.lstrip("0")
    decpt -= len(digits) - len(stripped)
    digits = stripped.rstrip("0")
    if not digits:
        return "0", 1
    return digits, decpt


def _group(digits, min_width):
    remaining = len(digits)
    pieces = []
    while True:
        l = 3
        l = min(l, max(max(remaining, min_width), 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        piece = "0" * n_zeros + digits[remaining - n_chars:remaining]
        pieces.append(piece)
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
    return pieces


def ffmt(x, spec):
    x = float(x)
    n = len(spec)
    pos = 0
    fill = " "
    align = None
    fill_specified = False
    if n - pos >= 2 and spec[pos + 1] in "<>=^":
        fill = spec[pos]
        align = spec[pos + 1]
        fill_specified = True
        pos += 2
    elif n - pos >= 1 and spec[pos] in "<>=^":
        align = spec[pos]
        pos += 1
    sign = "-"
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
    if not fill_specified and pos < n and spec[pos] == "0":
        fill = "0"
        if align is None:
            align = "="
        pos += 1
    if align is None:
        align = ">"

    def get_int(pos):
        start = pos
        while pos < n and spec[pos].isdecimal():
            pos += 1
        if pos == start:
            return None, pos
        v = int(spec[start:pos])
        if v > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        return v, pos

    width, pos = get_int(pos)
    if width is None:
        width = 0
    grouping = None
    if pos < n and spec[pos] == ",":
        grouping = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if grouping is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        if grouping == "_":
            raise ValueError("Cannot specify both ',' and '_'.")
    prec = None
    if pos < n and spec[pos] == ".":
        pos += 1
        prec, pos = get_int(pos)
        if prec is None:
            raise ValueError("Format specifier missing precision")
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = ""
    if n - pos == 1:
        typ = spec[pos]
    if typ not in ("", "e", "E", "f", "F", "g", "G", "%", "n"):
        raise ValueError("Unknown format code")
    if grouping and typ == "n":
        raise ValueError("Cannot specify grouping with 'n'")

    upper = typ in ("E", "F", "G")
    add_dot = False
    kind = typ
    if typ == "":
        add_dot = True
        kind = "r"
    elif typ == "n":
        kind = "g"
    elif typ in ("E", "F", "G"):
        kind = typ.lower()
    val = x
    percent = False
    if kind == "%":
        val = x * 100.0
        kind = "f"
        percent = True
    if kind == "r":
        if prec is not None:
            kind = "g"
    p = prec
    if p is None:
        p = 6

    neg = False
    int_part = ""
    point = ""
    remainder = ""
    is_zero = False

    if math.isnan(val):
        remainder = "nan"
        if upper:
            remainder = "NAN"
    elif math.isinf(val):
        neg = val < 0
        remainder = "INF" if upper else "inf"
    else:
        neg = math.copysign(1.0, val) < 0
        ax = abs(val)
        expstr = ""
        if kind == "f":
            nn, dd = ax.as_integer_ratio()
            N = _round_div(nn * 10 ** p, dd)
            is_zero = (N == 0)
            s = str(N)
            if p > 0:
                s = s.rjust(p + 1, "0")
                int_part, frac = s[:-p], s[-p:]
            else:
                int_part, frac = s, ""
        else:
            use_exp = False
            frac_alt_P = None
            if kind == "e":
                if ax == 0:
                    digits, e = "0" * (p + 1), 0
                else:
                    nn, dd = ax.as_integer_ratio()
                    digits, e = _sci_digits(nn, dd, p)
                decpt = e + 1
                use_exp = True
            elif kind == "g":
                P = p if p > 0 else 1
                if ax == 0:
                    digits, e = "0" * P, 0
                else:
                    nn, dd = ax.as_integer_ratio()
                    digits, e = _sci_digits(nn, dd, P - 1)
                decpt = e + 1
                digits = digits.rstrip("0") or "0"
                use_exp = decpt <= -4 or decpt > (P - 1 if add_dot else P)
                if alt:
                    frac_alt_P = P
            else:  # 'r'
                digits, decpt = _repr_digits(ax)
                use_exp = decpt <= -4 or decpt > 16
            is_zero = all(c == "0" for c in digits)
            if use_exp:
                ex = decpt - 1
                dp = 1
            else:
                ex = 0
                dp = decpt
            if use_exp:
                int_part, frac = digits[0], digits[1:]
            elif dp <= 0:
                int_part, frac = "0", "0" * (-dp) + digits
            elif dp >= len(digits):
                int_part, frac = digits + "0" * (dp - len(digits)), ""
            else:
                int_part, frac = digits[:dp], digits[dp:]
            fmin = 0
            if frac_alt_P is not None:
                fmin = frac_alt_P - dp
            if not use_exp and add_dot:
                fmin = max(fmin, 1)
            if len(frac) < fmin:
                frac = frac + "0" * (fmin - len(frac))
            if use_exp:
                es = "-" if ex < 0 else "+"
                ev = str(abs(ex))
                if len(ev) < 2:
                    ev = "0" + ev
                expstr = ("E" if upper else "e") + es + ev
        if frac or alt:
            point = "."
        remainder = frac + expstr
        if no_neg_0 and neg and is_zero:
            neg = False
    if percent:
        remainder += "%"

    if neg:
        sgn = "-"
    elif sign == "+":
        sgn = "+"
    elif sign == " ":
        sgn = " "
    else:
        sgn = ""

    non_digit = len(sgn) + len(point) + len(remainder)
    if int_part:
        if grouping:
            min_width = width - non_digit if (fill == "0" and align == "=") else 0
            pieces = _group(int_part, min_width)
            grouped = grouping.join(reversed(pieces))
        else:
            grouped = int_part
    else:
        grouped = ""
    n_padding = width - (non_digit + len(grouped))
    lpad = rpad = spad = 0
    if n_padding > 0:
        if align == "<":
            rpad = n_padding
        elif align == "^":
            lpad = n_padding // 2
            rpad = n_padding - lpad
        elif align == "=":
            spad = n_padding
        else:
            lpad = n_padding
    return (fill * lpad + sgn + fill * spad + grouped + point + remainder
            + fill * rpad)
