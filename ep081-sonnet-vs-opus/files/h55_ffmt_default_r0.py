import math

_DIGITS = "0123456789"


def _parse_spec(spec):
    """Parse a float format spec. Raises ValueError where CPython does."""
    n = len(spec)
    i = 0
    fill = " "
    fill_given = False
    align = None
    if n >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        fill_given = True
        align = spec[1]
        i = 2
    elif n >= 1 and spec[0] in "<>=^":
        align = spec[0]
        i = 1

    sign = "-"
    if i < n and spec[i] in "+- ":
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

    if i < n and spec[i] == "0" and not fill_given:
        fill = "0"
        if align is None:
            align = "="
        i += 1

    width = None
    j = i
    while i < n and spec[i] in _DIGITS:
        i += 1
    if i > j:
        width = int(spec[j:i])

    grouping = None
    if i < n and spec[i] in ",_":
        grouping = spec[i]
        i += 1

    precision = None
    if i < n and spec[i] == ".":
        i += 1
        j = i
        while i < n and spec[i] in _DIGITS:
            i += 1
        if i == j:
            raise ValueError("Format specifier missing precision")
        precision = int(spec[j:i])

    ftype = None
    if i < n:
        if n - i != 1:
            raise ValueError("Invalid format specifier")
        ftype = spec[i]
        if ftype not in "eEfFgGn%":
            raise ValueError("Unknown format code '" + ftype + "' for object of type 'float'")

    if grouping is not None and ftype == "n":
        raise ValueError("Cannot specify '" + grouping + "' with 'n'.")

    return fill, align, sign, z, alt, width, grouping, precision, ftype


def _rdiv(num, den):
    """round(num/den) with round-half-even; num >= 0, den > 0."""
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and (q & 1)):
        q += 1
    return q


def _ge_pow10(n, d, k):
    """Return True if n/d >= 10**k."""
    if k >= 0:
        return n >= d * 10 ** k
    return n * 10 ** (-k) >= d


def _siground(a, N):
    """For finite a > 0, return (q, e) where q has exactly N digits and
    q * 10**(e-N+1) is a rounded to N significant digits (half-even, exact)."""
    n, d = a.as_integer_ratio()
    e = int(math.floor(math.log10(a)))
    while not _ge_pow10(n, d, e):
        e -= 1
    while _ge_pow10(n, d, e + 1):
        e += 1
    s = e - N + 1
    if s >= 0:
        q = _rdiv(n, d * 10 ** s)
    else:
        q = _rdiv(n * 10 ** (-s), d)
    if q == 10 ** N:
        q //= 10
        e += 1
    return q, e


def _shortest(a):
    """Shortest round-tripping digits of positive finite a: (digits, e) with
    value = d0.d1d2... * 10**e."""
    s = repr(a)
    mant, _, ex = s.partition("e")
    exp = int(ex) if ex else 0
    ip, _, fr = mant.partition(".")
    digits = ip + fr
    e = len(ip) - 1 + exp
    while len(digits) > 1 and digits[0] == "0":
        digits = digits[1:]
        e -= 1
    digits = digits.rstrip("0") or "0"
    return digits, e


def _expo(e):
    return ("-" if e < 0 else "+") + str(abs(e)).rjust(2, "0")


def _finite_body(a, kind, prec, alt, upper):
    """Return (integer_part_digits, remainder) for finite non-negative a.
    kind: 'e' (exponent), 'f' (fixed), 'g' (general), 'gp' (no type, with
    precision), 'r' (no type, no precision)."""
    if kind == "e":
        p = 6 if prec is None else prec
        if a == 0:
            digs = "0" * (p + 1)
            e = 0
        else:
            q, e = _siground(a, p + 1)
            digs = str(q)
        ip = digs[0]
        fr = digs[1:]
        rest = ("." + fr) if (fr or alt) else ""
        rest += ("E" if upper else "e") + _expo(e)
        return ip, rest

    if kind == "f":
        p = 6 if prec is None else prec
        n, d = a.as_integer_ratio()
        q = _rdiv(n * 10 ** p, d)
        s = str(q).rjust(p + 1, "0")
        ip = s[: len(s) - p]
        fr = s[len(s) - p:]
        rest = ("." + fr) if (p > 0 or alt) else ""
        return ip, rest

    # general family: 'g', 'gp', 'r'
    if kind == "r":
        if a == 0:
            digs, e = "0", 0
        else:
            digs, e = _shortest(a)
        T = 16
        strip = False
        force_dot = True
    else:
        P = 6 if prec is None else prec
        if P == 0:
            P = 1
        if a == 0:
            digs, e = "0" * P, 0
        else:
            q, e = _siground(a, P)
            digs = str(q)
        T = P
        strip = not alt
        force_dot = (kind == "gp")

    if -4 <= e < T:
        if e >= 0:
            ip = (digs + "0" * (e + 1))[: e + 1]
            fr = digs[e + 1:]
        else:
            ip = "0"
            fr = "0" * (-e - 1) + digs
        if strip:
            fr = fr.rstrip("0")
        if fr:
            rest = "." + fr
        elif alt:
            rest = "."
        elif force_dot:
            rest = ".0"
        else:
            rest = ""
        return ip, rest

    ip = digs[0]
    fr = digs[1:]
    if strip:
        fr = fr.rstrip("0")
    rest = ("." + fr) if (fr or alt) else ""
    rest += ("E" if upper else "e") + _expo(e)
    return ip, rest


def _group(s, sep):
    out = []
    while len(s) > 3:
        out.append(s[-3:])
        s = s[:-3]
    out.append(s)
    return sep.join(reversed(out))


def _group_min(ip, sep, W):
    """Group integer digits with separators so that the grouped string has
    length at least W, padding with leading zeros (zero-padding with grouping)."""
    if len(ip) + (len(ip) - 1) // 3 >= W:
        return _group(ip, sep)
    mm = max(len(ip), (3 * W) // 4 - 2)
    while mm + (mm - 1) // 3 < W:
        mm += 1
    return _group(ip.rjust(mm, "0"), sep)


def _is_zero_mantissa(ip, rest):
    for c in ip + rest:
        if c in "eE":
            break
        if c in "123456789":
            return False
    return True


def ffmt(x, spec):
    x = float(x)
    fill, align, sign, z, alt, width, grouping, precision, ftype = _parse_spec(spec)

    pct = ftype == "%"
    val = x * 100.0 if pct else x
    upper = ftype in ("E", "F", "G")

    if math.isfinite(val):
        neg = math.copysign(1.0, val) < 0
        a = abs(val)
        if ftype is None:
            kind = "r" if precision is None else "gp"
        elif ftype in ("e", "E"):
            kind = "e"
        elif ftype in ("f", "F", "%"):
            kind = "f"
        else:
            kind = "g"
        ip, rest = _finite_body(a, kind, precision, alt, upper)
        if pct:
            rest += "%"
        if z and neg and _is_zero_mantissa(ip, rest):
            neg = False
    else:
        if val != val:  # nan: never carries a minus sign
            neg = False
            txt = "nan"
        else:
            neg = val < 0
            txt = "inf"
        if upper:
            txt = txt.upper()
        ip = txt
        rest = "%" if pct else ""
        grouping = None
        if fill == "0" and align == "=":
            fill = " "
            align = ">"

    if neg:
        sg = "-"
    elif sign == "+":
        sg = "+"
    elif sign == " ":
        sg = " "
    else:
        sg = ""

    w = 0 if width is None else width

    if fill == "0" and align == "=":
        target = w - len(sg) - len(rest)
        if grouping is not None:
            ipg = _group_min(ip, grouping, target)
        else:
            ipg = ip.rjust(target, "0") if target > len(ip) else ip
        return sg + ipg + rest

    ipg = _group(ip, grouping) if grouping is not None else ip
    body = ipg + rest
    out = sg + body
    pad = w - len(out)
    if pad > 0:
        al = align if align is not None else ">"
        if al == "<":
            out = out + fill * pad
        elif al == "^":
            left = pad // 2
            out = fill * left + out + fill * (pad - left)
        elif al == "=":
            out = sg + fill * pad + body
        else:
            out = fill * pad + out
    return out
