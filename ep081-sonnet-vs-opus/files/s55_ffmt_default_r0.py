import math

_ALIGN = "<>=^"


def _round_div(n, d):
    q, r = divmod(n, d)
    r2 = 2 * r
    if r2 > d or (r2 == d and (q & 1)):
        q += 1
    return q


def _ge_pow10(n, d, e):
    # is n/d >= 10**e ?
    if e >= 0:
        return n >= d * 10 ** e
    return n * 10 ** (-e) >= d


def _sci_digits(x, p):
    """p+1 correctly rounded significant digits of x>=0 and decimal exponent."""
    if x == 0:
        return "0" * (p + 1), 0
    n, d = x.as_integer_ratio()
    e = int(math.floor(math.log10(x)))
    while not _ge_pow10(n, d, e):
        e -= 1
    while _ge_pow10(n, d, e + 1):
        e += 1
    num = n * 10 ** max(p - e, 0)
    den = d * 10 ** max(e - p, 0)
    N = _round_div(num, den)
    if N >= 10 ** (p + 1):
        e += 1
        N //= 10
    return str(N), e


def _fixed_digits(x, p):
    n, d = x.as_integer_ratio()
    N = _round_div(n * 10 ** p, d)
    s = str(N).rjust(p + 1, "0")
    k = len(s) - p
    return s[:k], s[k:]


def _shortest(x):
    if x == 0:
        return "0", 0
    r = repr(x)
    mant, _, ex = r.partition("e")
    ex = int(ex) if ex else 0
    ip, _, fp = mant.partition(".")
    digits = ip + fp
    point = len(ip) + ex
    lead = len(digits) - len(digits.lstrip("0"))
    digits = digits[lead:]
    point -= lead
    digits = digits.rstrip("0")
    return digits, point - 1


def _exp_str(e, echar):
    return echar + ("+" if e >= 0 else "-") + str(abs(e)).rjust(2, "0")


def _group(digits, min_width, sep):
    remaining = len(digits)
    pieces = []
    mw = min_width
    while True:
        l = min(3, max(max(remaining, mw), 1))
        nz = max(0, l - remaining)
        nc = max(0, min(remaining, l))
        pieces.append("0" * nz + digits[remaining - nc:remaining])
        remaining -= nc
        mw -= l
        if remaining <= 0 and mw <= 0:
            break
        mw -= len(sep)
    return sep.join(reversed(pieces))


def _get_int(spec, pos):
    n = len(spec)
    start = pos
    while pos < n and spec[pos].isdecimal():
        pos += 1
    if pos == start:
        return -1, pos
    v = int(spec[start:pos])
    if v > (1 << 63) - 1:
        raise ValueError("Too many decimal digits in format string")
    return v, pos


def ffmt(x, spec):
    x = float(x)
    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    align_spec = False
    fill_spec = False
    if n - pos >= 2 and spec[1] in _ALIGN:
        fill = spec[0]
        align = spec[1]
        align_spec = fill_spec = True
        pos = 2
    elif n - pos >= 1 and spec[0] in _ALIGN:
        align = spec[0]
        align_spec = True
        pos = 1
    sign = "-"
    if pos < n and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1
    noneg0 = False
    if pos < n and spec[pos] == "z":
        noneg0 = True
        pos += 1
    alt = False
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1
    if not fill_spec and pos < n and spec[pos] == "0":
        fill = "0"
        if not align_spec:
            align = "="
        pos += 1
    width, pos = _get_int(spec, pos)
    sep = ""
    if pos < n and spec[pos] == ",":
        sep = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        if sep == "_":
            raise ValueError("Cannot specify both ',' and '_'.")
    precision = -1
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, pos2 = _get_int(spec, pos)
        if pos2 == pos:
            raise ValueError("Format specifier missing precision")
        pos = pos2
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = None
    if n - pos == 1:
        typ = spec[pos]
    if typ is not None and typ not in "eEfFgGn%":
        raise ValueError("Unknown format code")
    if sep and typ == "n":
        raise ValueError("Cannot specify ',' with 'n'.")

    # ---- number formatting ----
    val = x
    pct = typ == "%"
    if pct:
        val = x * 100.0
    t = typ
    adddot0 = False
    if pct:
        t = "f"
    elif typ is None:
        t = "r"
        adddot0 = True
    elif typ == "n":
        t = "g"
    upper = typ is not None and typ in "EFG"
    echar = "E" if upper else "e"

    prec = precision
    if prec < 0:
        prec = 0 if t == "r" else 6
    elif t == "r":
        t = "g"

    isnan = val != val
    isinf = (not isnan) and abs(val) == math.inf
    neg = (not isnan) and math.copysign(1.0, val) < 0
    a = abs(val)

    if isnan or isinf:
        body = "nan" if isnan else "inf"
        if upper:
            body = body.upper()
        iszero = False
    elif t == "f":
        ip, fp = _fixed_digits(a, prec)
        iszero = int(ip + fp) == 0
        body = ip
        if fp or alt:
            body += "." + fp
    elif t == "e":
        digits, e = _sci_digits(a, prec)
        iszero = set(digits) <= {"0"}
        body = digits[0]
        if prec > 0 or alt:
            body += "." + digits[1:]
        body += _exp_str(e, echar)
    else:  # 'g' or 'r'
        if t == "r":
            digits, e = _shortest(a)
            use_exp = e < -4 or e >= 16
        else:
            P = prec if prec > 0 else 1
            digits, e = _sci_digits(a, P - 1)
            use_exp = e < -4 or e >= (P - 1 if adddot0 else P)
            if not alt:
                digits = digits.rstrip("0") or "0"
        iszero = set(digits) <= {"0"}
        if use_exp:
            body = digits[0]
            if len(digits) > 1 or alt:
                body += "." + digits[1:]
            body += _exp_str(e, echar)
        else:
            if e >= 0:
                if len(digits) <= e + 1:
                    ip = digits + "0" * (e + 1 - len(digits))
                    fp = ""
                else:
                    ip = digits[:e + 1]
                    fp = digits[e + 1:]
            else:
                ip = "0"
                fp = "0" * (-e - 1) + digits
            body = ip
            if fp:
                body += "." + fp
            elif adddot0:
                body += ".0"
            elif alt:
                body += "."
    if pct:
        body += "%"
    if noneg0 and iszero:
        neg = False

    # ---- layout ----
    i = 0
    while i < len(body) and "0" <= body[i] <= "9":
        i += 1
    digits_part = body[:i]
    has_dec = i < len(body) and body[i] == "."
    remainder = body[i + 1:] if has_dec else body[i:]

    if sign == "+":
        sgn = "-" if neg else "+"
    elif sign == " ":
        sgn = "-" if neg else " "
    else:
        sgn = "-" if neg else ""

    n_non = len(sgn) + (1 if has_dec else 0) + len(remainder)
    if fill == "0" and align == "=":
        min_width = width - n_non
    else:
        min_width = 0
    if not digits_part:
        grouped = ""
    elif sep:
        grouped = _group(digits_part, min_width, sep)
    else:
        grouped = "0" * max(0, min_width - len(digits_part)) + digits_part

    padding = width - (n_non + len(grouped))
    lpad = spad = rpad = 0
    if padding > 0:
        if align == "<":
            rpad = padding
        elif align == "^":
            lpad = padding // 2
            rpad = padding - lpad
        elif align == "=":
            spad = padding
        else:
            lpad = padding
    return (fill * lpad + sgn + fill * spad + grouped
            + ("." if has_dec else "") + remainder + fill * rpad)
