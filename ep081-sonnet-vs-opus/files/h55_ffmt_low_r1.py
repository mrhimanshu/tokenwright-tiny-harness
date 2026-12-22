import math

_ALIGNS = "<>=^"
_SIGNS = "+- "
_TYPES = (None, "e", "E", "f", "F", "g", "G", "n", "%")


def _parse_spec(spec):
    """Parse a float format spec. Raises ValueError exactly where CPython does."""
    n = len(spec)
    i = 0
    fill = " "
    align = None
    fill_given = False
    if n >= 2 and spec[1] in _ALIGNS:
        fill = spec[0]
        align = spec[1]
        fill_given = True
        i = 2
    elif n >= 1 and spec[0] in _ALIGNS:
        align = spec[0]
        i = 1

    sign = "-"
    if i < n and spec[i] in _SIGNS:
        sign = spec[i]
        i += 1

    z = False
    if i < n and spec[i] == "z":
        z = True
        i += 1

    alt = False
    if i < n and spec[i] == "#":
        alt = True
        i += 1

    # zero-padding flag (default alignment for floats is '>', so '=' is implied)
    if not fill_given and i < n and spec[i] == "0":
        fill = "0"
        if align is None:
            align = "="
        i += 1

    j = i
    while j < n and "0" <= spec[j] <= "9":
        j += 1
    width = int(spec[i:j]) if j > i else None
    i = j

    grouping = None
    if i < n and spec[i] == ",":
        grouping = ","
        i += 1
    if i < n and spec[i] == "_":
        if grouping is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = "_"
        i += 1
    if i < n and spec[i] == "," and grouping == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    prec = None
    if i < n and spec[i] == ".":
        i += 1
        j = i
        while j < n and "0" <= spec[j] <= "9":
            j += 1
        if j == i:
            raise ValueError("Format specifier missing precision")
        prec = int(spec[i:j])
        i = j

    if n - i > 1:
        raise ValueError("Invalid format specifier")
    typ = None
    if n - i == 1:
        typ = spec[i]
        i += 1
    if typ not in _TYPES:
        raise ValueError("Unknown format code '%s' for object of type 'float'" % typ)
    if grouping is not None and typ not in (None, "e", "E", "f", "F", "g", "G", "%"):
        raise ValueError("Cannot specify '%s' with '%s'." % (grouping, typ))

    return dict(fill=fill, align=align, sign=sign, z=z, alt=alt,
                width=width, grouping=grouping, prec=prec, typ=typ)


def _sround(n, d, s):
    """round-half-even of (n/d) * 10**s, exact."""
    if s >= 0:
        num, den = n * 10 ** s, d
    else:
        num, den = n, d * 10 ** (-s)
    q, r = divmod(num, den)
    t = 2 * r
    if t > den or (t == den and (q & 1)):
        q += 1
    return q


def _sfloor(n, d, s):
    """floor of (n/d) * 10**s, exact."""
    if s >= 0:
        num, den = n * 10 ** s, d
    else:
        num, den = n, d * 10 ** (-s)
    return num // den


def _exp10(a, n, d):
    """Exponent e with 10**e <= a < 10**(e+1), for a > 0."""
    e = int(math.floor(math.log10(a)))
    while _sfloor(n, d, -e) < 1:
        e -= 1
    while _sfloor(n, d, -e) >= 10:
        e += 1
    return e


def _sci_digits(a, n, d, p):
    """Mantissa digits (ip, fp) with p fraction digits, and exponent."""
    if n == 0:
        return "0", "0" * p, 0
    e = _exp10(a, n, d)
    M = _sround(n, d, p - e)
    if M == 10 ** (p + 1):
        M //= 10
        e += 1
    s = str(M)
    return s[0], s[1:], e


def _expstr(e, letter):
    sgn = "+" if e >= 0 else "-"
    return letter + sgn + str(abs(e)).rjust(2, "0")


def _shortest(a):
    """Shortest round-tripping digits (no trailing zeros) and decimal exponent of
    the first significant digit, for a > 0 finite, using repr()."""
    r = repr(a)
    if "e" in r:
        mant, ex = r.split("e")
        ex = int(ex)
    else:
        mant, ex = r, 0
    if "." in mant:
        ip, fp = mant.split(".")
    else:
        ip, fp = mant, ""
    alld = ip + fp
    stripped = alld.lstrip("0")
    lz = len(alld) - len(stripped)
    digs = stripped.rstrip("0")
    e = len(ip) - 1 - lz + ex
    return digs, e


def _finite_parts(a, typ, prec, alt):
    """Return (int_digits, frac_digits, exponent_suffix, dot) for finite a >= 0."""
    n, d = a.as_integer_ratio()

    if typ is None and prec is None:
        # repr-like behaviour
        if n == 0:
            return "0", "0", "", True
        digs, e = _shortest(a)
        if -4 <= e < 16:
            if e >= 0:
                ip = digs[:e + 1].ljust(e + 1, "0")
                fp = digs[e + 1:]
            else:
                ip = "0"
                fp = "0" * (-e - 1) + digs
            if not fp:
                fp = "0"
            return ip, fp, "", True
        ip = digs[0]
        fp = digs[1:]
        return ip, fp, _expstr(e, "e"), (alt or bool(fp))

    if typ in ("e", "E"):
        p = 6 if prec is None else prec
        ip, fp, e = _sci_digits(a, n, d, p)
        return ip, fp, _expstr(e, typ), (alt or bool(fp))

    if typ in ("f", "F"):
        p = 6 if prec is None else prec
        M = _sround(n, d, p)
        s = str(M).rjust(p + 1, "0")
        ip = s[:len(s) - p]
        fp = s[len(s) - p:]
        return ip, fp, "", (alt or bool(fp))

    # 'g' rules (also used for no-type with an explicit precision)
    P = 6 if prec is None else prec
    if P == 0:
        P = 1
    if n == 0:
        X = 0
    else:
        e0 = _exp10(a, n, d)
        X = e0 + (1 if _sround(n, d, P - 1 - e0) == 10 ** P else 0)
    letter = "E" if typ == "G" else "e"
    if -4 <= X < P:
        p = P - 1 - X
        M = _sround(n, d, p)
        s = str(M).rjust(p + 1, "0")
        ip = s[:len(s) - p]
        fp = s[len(s) - p:]
        expo = ""
        fixed = True
    else:
        ip, fp, e = _sci_digits(a, n, d, P - 1)
        expo = _expstr(e, letter)
        fixed = False
    if not alt:
        fp = fp.rstrip("0")
    if typ is None and fixed and not fp:
        fp = "0"
    dot = alt or bool(fp)
    return ip, fp, expo, dot


def _group(s, sep):
    parts = []
    i = len(s)
    while i > 0:
        parts.append(s[max(0, i - 3):i])
        i -= 3
    return sep.join(reversed(parts))


def ffmt(x, spec: str) -> str:
    f = _parse_spec(spec)
    fill = f["fill"]
    align = f["align"]
    sign = f["sign"]
    z = f["z"]
    alt = f["alt"]
    width = f["width"]
    sep = f["grouping"]
    prec = f["prec"]
    typ = f["typ"]

    x = float(x)
    pct = False
    if typ == "%":
        pct = True
        typ = "f"
        x = x * 100.0
    if typ == "n":
        typ = "g"
    upper = typ in ("E", "F", "G")

    finite = True
    dot = False
    fp = ""
    expo = ""
    if math.isnan(x):
        finite = False
        neg = False
        ip = "NAN" if upper else "nan"
    elif math.isinf(x):
        finite = False
        neg = x < 0
        ip = "INF" if upper else "inf"
    else:
        neg = math.copysign(1.0, x) < 0
        ip, fp, expo, dot = _finite_parts(abs(x), typ, prec, alt)

    is_zero = finite and not any(c in "123456789" for c in ip + fp)
    if neg and z and is_zero:
        neg = False

    rest = ("." if dot else "") + fp + expo
    if pct:
        rest += "%"

    if neg:
        sign_str = "-"
    elif sign == "+":
        sign_str = "+"
    elif sign == " ":
        sign_str = " "
    else:
        sign_str = ""

    if align is None:
        align = ">"
    zero_pad = (align == "=" and fill == "0" and width is not None)

    if zero_pad:
        target = width - len(sign_str) - len(rest)
        if finite and sep:
            digits = ip
            cur = _group(digits, sep)
            while len(cur) < target:
                digits = "0" + digits
                cur = _group(digits, sep)
            ip = cur
        else:
            ip = "0" * max(0, target - len(ip)) + ip
    elif finite and sep:
        ip = _group(ip, sep)

    body = sign_str + ip + rest
    if width is not None and len(body) < width:
        pad = width - len(body)
        if align == "<":
            body = body + fill * pad
        elif align == "^":
            left = pad // 2
            body = fill * left + body + fill * (pad - left)
        elif align == "=":
            body = sign_str + fill * pad + ip + rest
        else:
            body = fill * pad + body
    return body
