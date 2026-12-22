import math
import sys
import unicodedata

_INT_MAX = 2**31 - 1


def _get_integer(spec, pos):
    """Parse a run of decimal digits, like get_integer() in CPython."""
    acc = 0
    count = 0
    n = len(spec)
    while pos < n:
        dv = unicodedata.decimal(spec[pos], None)
        if dv is None:
            break
        if acc > (sys.maxsize - dv) // 10:
            raise ValueError("Too many decimal digits in format string")
        acc = acc * 10 + dv
        pos += 1
        count += 1
    return acc, pos, count


def _round_half_even(num, den):
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and (q & 1)):
        q += 1
    return q


def _floor_log10(n, d):
    e = len(str(n)) - len(str(d))

    def ge(k):  # n/d >= 10**k
        if k < 0:
            return n * 10 ** (-k) >= d
        return n >= d * 10 ** k

    while not ge(e):
        e -= 1
    while ge(e + 1):
        e += 1
    return e


def _digits_sig(a, ndig):
    """Mode 2: round to ndig significant digits. Returns (digits, decpt)."""
    if a == 0.0:
        return "0", 1
    n, d = a.as_integer_ratio()
    # A double has at most 767 significant digits; beyond that it is exact.
    ndig_eff = min(ndig, 800)
    e = _floor_log10(n, d)
    decpt = e + 1
    shift = ndig_eff - decpt
    if shift >= 0:
        num, den = n * 10 ** shift, d
    else:
        num, den = n, d * 10 ** (-shift)
    q = _round_half_even(num, den)
    if q >= 10 ** ndig_eff:
        q //= 10
        decpt += 1
    return str(q).rstrip("0"), decpt


def _digits_fixed(a, prec):
    """Mode 3: round to prec digits after the point. Returns (digits, decpt)."""
    if a == 0.0:
        return "0", 1
    n, d = a.as_integer_ratio()
    # At most 1074 fractional digits are needed for an exact representation.
    prec_eff = min(prec, 1100)
    q = _round_half_even(n * 10 ** prec_eff, d)
    if q == 0:
        return "0", 1
    s = str(q)
    decpt = len(s) - prec_eff
    return s.rstrip("0"), decpt


def _digits_repr(a):
    r = repr(a)
    mant, _, ex = r.partition("e")
    exv = int(ex) if ex else 0
    ip, _, fp = mant.partition(".")
    ds = ip + fp
    decpt = len(ip) + exv
    st = ds.lstrip("0")
    if not st:
        return "0", 1
    decpt -= len(ds) - len(st)
    return st.rstrip("0"), decpt


def _double_to_string(val, code, precision, add_dot_0, alt, no_neg_0, upper):
    if math.isnan(val):
        return "NAN" if upper else "nan"
    if math.isinf(val):
        return ("-" if val < 0 else "") + ("INF" if upper else "inf")

    if code == "e":
        precision += 1
    elif code == "g":
        if precision == 0:
            precision = 1

    sign = math.copysign(1.0, val) < 0
    a = abs(val)

    if code == "r":
        digits, decpt = _digits_repr(a)
    elif code == "f":
        digits, decpt = _digits_fixed(a, precision)
    else:
        digits, decpt = _digits_sig(a, precision)

    if no_neg_0 and sign and digits == "0":
        sign = False

    nd = len(digits)
    use_exp = False
    vend = nd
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
    else:  # 'r'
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

    out = []
    if sign:
        out.append("-")
    if decpt <= 0:
        out.append("0" * (decpt - vstart))
        out.append(".")
        out.append("0" * (-decpt))
    else:
        out.append("0" * (-vstart))

    if 0 < decpt <= nd:
        out.append(digits[:decpt])
        out.append(".")
        out.append(digits[decpt:])
    else:
        out.append(digits)

    if nd < decpt:
        out.append("0" * (decpt - nd))
        out.append(".")
        out.append("0" * (vend - decpt))
    else:
        out.append("0" * (vend - nd))

    s = "".join(out)
    if s.endswith(".") and not alt:
        s = s[:-1]

    if use_exp:
        e_ch = "E" if upper else "e"
        es = "+" if exp >= 0 else "-"
        ad = str(abs(exp))
        if len(ad) < 2:
            ad = "0" + ad
        s += e_ch + es + ad
    return s


def _group(D, min_width, sep):
    min_width = max(0, min_width)
    remaining = len(D)
    if not sep:
        l = max(remaining, min_width, 1)
        nz = max(0, l - remaining)
        return "0" * nz + D
    chunks = []
    pos = len(D)
    while True:
        l = min(3, max(remaining, min_width, 1))
        nz = max(0, l - remaining)
        nc = max(0, min(remaining, l))
        chunks.append("0" * nz + D[pos - nc:pos])
        pos -= nc
        remaining -= nc
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(chunks))


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    n = len(spec)
    pos = 0
    fill = " "
    align = None
    fill_specified = False
    align_specified = False

    if n - pos >= 2 and spec[pos + 1] in "<>=^":
        fill = spec[pos]
        align = spec[pos + 1]
        fill_specified = True
        align_specified = True
        pos += 2
    elif n - pos >= 1 and spec[pos] in "<>=^":
        align = spec[pos]
        align_specified = True
        pos += 1

    sign_opt = None
    if pos < n and spec[pos] in "+- ":
        sign_opt = spec[pos]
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

    width, pos, cnt = _get_integer(spec, pos)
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

    precision = -1
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, pos, cnt = _get_integer(spec, pos)
        if cnt == 0:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    ftype = spec[pos] if n - pos == 1 else ""

    if thousands is not None:
        ok = ftype in ("d", "e", "f", "g", "E", "G", "%", "F", "")
        if thousands == "_" and ftype in ("b", "o", "x", "X"):
            ok = True
        if not ok:
            raise ValueError("Cannot specify ',' with '%s'." % ftype)

    if ftype not in ("", "e", "E", "f", "F", "g", "G", "n", "%"):
        raise ValueError("Unknown format code for object of type 'float'")

    if align is None:
        align = ">"

    if precision > _INT_MAX:
        raise ValueError("precision too big")

    add_dot_0 = False
    default_precision = 6
    t = ftype
    if t == "":
        add_dot_0 = True
        t = "r"
        default_precision = 0
    if t == "n":
        t = "g"
    val = x
    add_pct = False
    if t == "%":
        t = "f"
        val = val * 100
        add_pct = True

    if precision < 0:
        precision = default_precision
    elif t == "r":
        t = "g"

    upper = t in ("E", "F", "G")
    code = t.lower()

    buf = _double_to_string(val, code, precision, add_dot_0, alt, no_neg_0, upper)
    if add_pct:
        buf += "%"

    sign_char = ""
    if buf.startswith("-"):
        sign_char = "-"
        buf = buf[1:]

    i = 0
    while i < len(buf) and buf[i] in "0123456789":
        i += 1
    intpart = buf[:i]
    rest = buf[i:]
    has_decimal = rest.startswith(".")
    remainder = rest[1:] if has_decimal else rest

    if sign_opt == "+":
        sgn = "-" if sign_char == "-" else "+"
    elif sign_opt == " ":
        sgn = "-" if sign_char == "-" else " "
    else:
        sgn = "-" if sign_char == "-" else ""

    n_non = len(sgn) + (1 if has_decimal else 0) + len(remainder)
    if fill == "0" and align == "=":
        min_width = width - n_non
    else:
        min_width = 0

    if len(intpart) == 0:
        grouped = ""
    else:
        grouped = _group(intpart, min_width, thousands or "")

    n_padding = width - (n_non + len(grouped))
    lpad = spad = rpad = 0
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

    return (fill * lpad + sgn + fill * spad + grouped +
            ("." if has_decimal else "") + remainder + fill * rpad)
