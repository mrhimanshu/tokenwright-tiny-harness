"""Re-implementation of Python 3.11's format(float, spec) without using
format(), str.format(), __format__, %-formatting, f-string format specs
or the decimal module."""

import math
import unicodedata

_MAXSIZE = (1 << 63) - 1   # PY_SSIZE_T_MAX on 64-bit builds
_INT_MAX = (1 << 31) - 1


def _istr(n):
    """Decimal string of a non-negative int, safe for huge values
    (avoids the int max str digits limit)."""
    if n.bit_length() < 10000:
        return str(n)
    k = int(n.bit_length() * 0.30102999566398) // 2
    q, r = divmod(n, 10 ** k)
    s = _istr(r)
    return _istr(q) + "0" * (k - len(s)) + s


def _round_scaled(a, b, s):
    """Round (a/b) * 10**s to an integer, half to even, exactly."""
    if s >= 0:
        num, den = a * 10 ** s, b
    else:
        num, den = a, b * 10 ** (-s)
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and (q & 1)):
        q += 1
    return q


def _ge_pow10(a, b, k):
    """Return True if a/b >= 10**k."""
    if k >= 0:
        return a >= b * 10 ** k
    return a * 10 ** (-k) >= b


def _digits_mode2(v, n):
    """n significant digits, correctly rounded.
    Returns (digits, decpt) with trailing zeros stripped."""
    a, b = v.as_integer_ratio()
    k = len(str(a)) - len(str(b))
    while not _ge_pow10(a, b, k):
        k -= 1
    while _ge_pow10(a, b, k + 1):
        k += 1
    decpt = k + 1
    N = _round_scaled(a, b, n - decpt)
    if N >= 10 ** n:
        N //= 10
        decpt += 1
    d = _istr(N).rstrip("0")
    if not d:
        d = "0"
    return d, decpt


def _digits_mode3(v, p):
    """p digits after the decimal point, correctly rounded."""
    a, b = v.as_integer_ratio()
    N = _round_scaled(a, b, p)
    if N == 0:
        return "0", 1
    s = _istr(N)
    decpt = len(s) - p
    d = s.rstrip("0")
    return d, decpt


def _digits_mode0(v):
    """Shortest repr digits."""
    r = repr(v)
    if "e" in r:
        mant, e = r.split("e")
        exp = int(e)
    else:
        mant, exp = r, 0
    if "." in mant:
        ip, fp = mant.split(".")
    else:
        ip, fp = mant, ""
    d = ip + fp
    decpt = len(ip) + exp
    while len(d) > 1 and d[0] == "0":
        d = d[1:]
        decpt -= 1
    d = d.rstrip("0")
    if not d:
        return "0", 1
    return d, decpt


def _build(digits, decpt, sign, code, precision, add_dot_0, alt, upper):
    L = len(digits)
    use_exp = False
    exp = 0
    vend = L
    if code == "e":
        use_exp = True
        vend = precision
    elif code == "f":
        vend = decpt + precision
    elif code == "g":
        if decpt <= -4 or decpt > (precision - 1 if add_dot_0 else precision):
            use_exp = True
        if alt:
            vend = precision
    elif code == "r":
        if decpt <= -4 or decpt > 16:
            use_exp = True
    if use_exp:
        exp = decpt - 1
        decpt = 1
    vstart = decpt - 1 if decpt <= 0 else 0
    if not use_exp and add_dot_0:
        vend = vend if vend > decpt else decpt + 1
    else:
        vend = vend if vend > decpt else decpt
    out = []
    if sign:
        out.append("-")
    if decpt <= 0:
        out.append("0" * (decpt - vstart) + "." + "0" * (-decpt))
    else:
        out.append("0" * (-vstart))
    if 0 < decpt <= L:
        out.append(digits[:decpt] + "." + digits[decpt:])
    else:
        out.append(digits)
    if L < decpt:
        out.append("0" * (decpt - L) + "." + "0" * (vend - decpt))
    else:
        out.append("0" * (vend - L))
    s = "".join(out)
    if s.endswith(".") and not alt:
        s = s[:-1]
    if use_exp:
        es = str(abs(exp))
        if len(es) < 2:
            es = "0" + es
        s += ("E" if upper else "e") + ("-" if exp < 0 else "+") + es
    return s


def _double_to_string(val, code, precision, add_dot_0, alt, no_neg_0):
    upper = False
    if code in "EFG":
        upper = True
        code = code.lower()
    if code == "e":
        precision += 1
    elif code == "g":
        if precision == 0:
            precision = 1
    if math.isnan(val):
        return "NAN" if upper else "nan"
    neg = math.copysign(1.0, val) < 0
    if math.isinf(val):
        return ("-" if neg else "") + ("INF" if upper else "inf")
    v = abs(val)
    if v == 0.0:
        digits, decpt = "0", 1
    elif code == "e" or code == "g":
        digits, decpt = _digits_mode2(v, precision)
    elif code == "f":
        digits, decpt = _digits_mode3(v, precision)
    else:
        digits, decpt = _digits_mode0(v)
    if no_neg_0 and neg and (len(digits) == 0 or digits == "0"):
        neg = False
    return _build(digits, decpt, neg, code, precision, add_dot_0, alt, upper)


def _group(digits, min_width, sep):
    min_width = max(0, min_width)
    remaining = len(digits)
    if not sep:
        ln = max(remaining, min_width, 1)
        nz = max(0, ln - remaining)
        return "0" * nz + digits
    pos = len(digits)
    pieces = []
    use_sep = False
    while True:
        ln = min(3, max(remaining, min_width, 1))
        nz = max(0, ln - remaining)
        nc = max(0, min(remaining, ln))
        piece = "0" * nz + digits[pos - nc:pos]
        pos -= nc
        if use_sep:
            piece = piece + sep
        pieces.append(piece)
        use_sep = True
        remaining -= nc
        min_width -= ln
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return "".join(reversed(pieces))


def _get_integer(spec, pos):
    n = len(spec)
    acc = 0
    count = 0
    while pos < n and spec[pos].isdecimal():
        d = unicodedata.decimal(spec[pos], None)
        if d is None:
            break
        if acc > (_MAXSIZE - d) // 10:
            raise ValueError("Too many decimal digits in format string")
        acc = acc * 10 + d
        pos += 1
        count += 1
    return acc, count, pos


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    n = len(spec)
    pos = 0
    fill = " "
    align = None
    fill_specified = False
    align_specified = False
    if n >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        align = spec[1]
        fill_specified = align_specified = True
        pos = 2
    elif n >= 1 and spec[0] in "<>=^":
        align = spec[0]
        align_specified = True
        pos = 1
    fsign = None
    if pos < n and spec[pos] in "+- ":
        fsign = spec[pos]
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
        if not align_specified:
            align = "="
        pos += 1
    if align is None:
        align = ">"
    width, cnt, pos = _get_integer(spec, pos)
    if cnt == 0:
        width = -1
    thousands = None
    if pos < n and spec[pos] == ",":
        thousands = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if thousands is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        thousands = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        if thousands == "_":
            raise ValueError("Cannot specify both ',' and '_'.")
    precision = None
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, cnt, pos = _get_integer(spec, pos)
        if cnt == 0:
            raise ValueError("Format specifier missing precision")
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    ftype = spec[pos] if n - pos == 1 else ""
    if thousands is not None and ftype not in ("d", "e", "f", "g", "E", "G", "%", "F", ""):
        if not (thousands == "_" and ftype in "boxX" and ftype != ""):
            raise ValueError("Cannot specify '%s' with '%s'." % (thousands, ftype)
                             if False else "Invalid thousands separator")
    if ftype not in ("", "e", "E", "f", "F", "g", "G", "n", "%"):
        raise ValueError("Unknown format code for object of type 'float'")

    if precision is not None and precision > _INT_MAX:
        raise ValueError("precision too big")

    code = ftype
    add_dot_0 = False
    default_precision = 6
    if code == "":
        add_dot_0 = True
        code = "r"
        default_precision = 0
    if code == "n":
        code = "g"
    val = x
    add_pct = False
    if code == "%":
        code = "f"
        val = x * 100
        add_pct = True
    if precision is None:
        prec = default_precision
    else:
        prec = precision
        if code == "r":
            code = "g"

    buf = _double_to_string(val, code, prec, add_dot_0, alt, no_neg_0)
    if add_pct:
        buf += "%"

    sign_char = ""
    s = buf
    if s and s[0] == "-":
        sign_char = "-"
        s = s[1:]
    i = 0
    while i < len(s) and s[i] in "0123456789":
        i += 1
    intpart = s[:i]
    rest = s[i:]
    has_decimal = rest.startswith(".")
    if has_decimal:
        rest = rest[1:]

    if fsign == "+":
        signstr = "-" if sign_char else "+"
    elif fsign == " ":
        signstr = "-" if sign_char else " "
    else:
        signstr = sign_char

    if ftype == "n":
        sep = ""
    else:
        sep = thousands or ""

    n_non = len(signstr) + (1 if has_decimal else 0) + len(rest)
    if fill == "0" and align == "=":
        min_width = width - n_non
    else:
        min_width = 0
    if intpart:
        grouped = _group(intpart, min_width, sep)
    else:
        grouped = ""
    n_padding = width - (n_non + len(grouped))
    lp = sp = rp = 0
    if n_padding > 0:
        if align == "<":
            rp = n_padding
        elif align == "^":
            lp = n_padding // 2
            rp = n_padding - lp
        elif align == "=":
            sp = n_padding
        else:
            lp = n_padding
    return (fill * lp + signstr + fill * sp + grouped +
            ("." if has_decimal else "") + rest + fill * rp)
