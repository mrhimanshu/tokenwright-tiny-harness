import math

_DIGITS = "0123456789"


def _parse_spec(spec):
    """Parse a float format spec per Python 3.11's mini-language.

    Returns (fill, align, sign, z, alt, width, group, prec, typ).
    Raises ValueError for malformed specs.
    """
    n = len(spec)
    pos = 0
    fill = " "
    fill_given = False
    align = None
    if n >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        fill_given = True
        align = spec[1]
        pos = 2
    elif n >= 1 and spec[0] in "<>=^":
        align = spec[0]
        pos = 1

    sign = "-"
    if pos < n and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1

    z = False
    if pos < n and spec[pos] == "z":
        z = True
        pos += 1

    alt = False
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1

    if not fill_given and pos < n and spec[pos] == "0":
        fill = "0"
        if align is None:
            align = "="
        pos += 1

    start = pos
    while pos < n and spec[pos] in _DIGITS:
        pos += 1
    width = int(spec[start:pos]) if pos > start else None

    group = None
    if pos < n and spec[pos] == ",":
        group = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if group is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        group = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        raise ValueError("Cannot specify both ',' and '_'.")

    prec = None
    if pos < n and spec[pos] == ".":
        pos += 1
        start = pos
        while pos < n and spec[pos] in _DIGITS:
            pos += 1
        if pos == start:
            raise ValueError("Format specifier missing precision")
        prec = int(spec[start:pos])

    rem = spec[pos:]
    if len(rem) > 1:
        raise ValueError("Invalid format specifier")
    typ = rem if rem else None
    if typ is not None and typ not in ("e", "E", "f", "F", "g", "G", "%"):
        raise ValueError("Unknown format code '%s' for object of type 'float'" % typ)

    return fill, align, sign, z, alt, width, group, prec, typ


def _round_div(n, d, k):
    """Round-half-even of n * 10**k / d, using exact integer arithmetic."""
    if k >= 0:
        num, den = n * 10 ** k, d
    else:
        num, den = n, d * 10 ** (-k)
    q, r = divmod(num, den)
    if 2 * r > den or (2 * r == den and (q & 1)):
        q += 1
    return q


def _cmp_pow10(n, d, k):
    """Sign of (n/d) - 10**k, exactly."""
    if k >= 0:
        a, b = n, d * 10 ** k
    else:
        a, b = n * 10 ** (-k), d
    return (a > b) - (a < b)


def _floor_log10(ax, n, d):
    """Exact floor(log10(n/d)) for positive n/d (ax is the float estimate source)."""
    e = int(math.floor(math.log10(ax)))
    while _cmp_pow10(n, d, e) < 0:
        e -= 1
    while _cmp_pow10(n, d, e + 1) >= 0:
        e += 1
    return e


def _sig(n, d, E, nd):
    """Round n/d to nd significant digits given exact decimal exponent E.

    Returns (q, E) where q has exactly nd digits (as an integer) and E is
    the (possibly bumped) decimal exponent.
    """
    q = _round_div(n, d, nd - 1 - E)
    if q >= 10 ** nd:
        q //= 10
        E += 1
    return q, E


def _expstr(E):
    return ("-" if E < 0 else "+") + str(abs(E)).rjust(2, "0")


def _render_f(ax, prec, alt):
    p = 6 if prec is None else prec
    n, d = ax.as_integer_ratio()
    q = _round_div(n, d, p)
    s = str(q).rjust(p + 1, "0")
    if p > 0:
        body = s[:-p] + "." + s[-p:]
    else:
        body = s + ("." if alt else "")
    return body, q == 0


def _render_e(ax, prec, alt):
    p = 6 if prec is None else prec
    if ax == 0:
        Q, E = 0, 0
    else:
        n, d = ax.as_integer_ratio()
        E = _floor_log10(ax, n, d)
        Q, E = _sig(n, d, E, p + 1)
    s = str(Q).rjust(p + 1, "0")
    mant = s[0] + ("." + s[1:] if (p > 0 or alt) else "")
    return mant + "e" + _expstr(E), ax == 0


def _render_g(ax, prec, alt):
    P = 6 if prec is None else prec
    if P == 0:
        P = 1
    n, d = ax.as_integer_ratio()
    if ax == 0:
        Q, E = 0, 0
    else:
        E = _floor_log10(ax, n, d)
        Q, E = _sig(n, d, E, P)
    if -4 <= E < P:
        dec = P - 1 - E
        q = _round_div(n, d, dec)
        s = str(q).rjust(dec + 1, "0")
        if dec > 0:
            ip, fp = s[:-dec], s[-dec:]
        else:
            ip, fp = s, ""
        if not alt:
            fp = fp.rstrip("0")
        body = ip + ("." + fp if (fp or alt) else "")
    else:
        s = str(Q).rjust(P, "0")
        rest = s[1:] if alt else s[1:].rstrip("0")
        body = s[0] + ("." + rest if (rest or alt) else "") + "e" + _expstr(E)
    return body, ax == 0


def _render_repr(ax):
    """Shortest round-trip representation (no-type, no-precision mode)."""
    if ax == 0:
        return "0.0", True
    s = repr(ax)
    ex = 0
    if "e" in s:
        m, _, exs = s.partition("e")
        ex = int(exs)
    else:
        m = s
    intp, _, frac = m.partition(".")
    digits = intp + frac
    point = len(intp) + ex
    i = 0
    while i < len(digits) - 1 and digits[i] == "0":
        i += 1
    digits = digits[i:]
    point -= i
    digits = digits.rstrip("0") or "0"
    E = point - 1
    if -4 <= E < 16:
        if E >= 0:
            ip = digits[:E + 1].ljust(E + 1, "0")
            fp = digits[E + 1:]
            body = ip + "." + (fp or "0")
        else:
            body = "0." + "0" * (-E - 1) + digits
    else:
        body = digits[0] + ("." + digits[1:] if len(digits) > 1 else "") + "e" + _expstr(E)
    return body, False


def _group(mid, sep, minw):
    """Insert separators into a run of integer digits.

    If minw is given, zeros are added on the left (and grouped) so that the
    total length including separators is at least minw.
    """
    n = len(mid)
    D = n
    if minw is not None:
        while D + (D - 1) // 3 < minw:
            D += 1
    s = mid.rjust(D, "0")
    parts = []
    while len(s) > 3:
        parts.append(s[-3:])
        s = s[:-3]
    parts.append(s)
    parts.reverse()
    return sep.join(parts)


def ffmt(x: float, spec: str) -> str:
    fill, align, sign_opt, z, alt, width, group, prec, typ = _parse_spec(spec)
    x = float(x)

    neg = math.copysign(1.0, x) < 0
    rzero = False
    finite = True

    if math.isnan(x):
        body = "nan"
        neg = False
        finite = False
        if typ == "%":
            body += "%"
    elif math.isinf(x):
        body = "inf"
        finite = False
        if typ == "%":
            body += "%"
    else:
        ax = abs(x)
        if typ == "%":
            body, rzero = _render_f(ax * 100.0, prec, alt)
            body += "%"
        elif typ in ("f", "F"):
            body, rzero = _render_f(ax, prec, alt)
        elif typ in ("e", "E"):
            body, rzero = _render_e(ax, prec, alt)
        elif typ in ("g", "G"):
            body, rzero = _render_g(ax, prec, alt)
        elif prec is None:
            body, rzero = _render_repr(ax)
        else:
            body, rzero = _render_g(ax, prec, alt)
            if "e" not in body and "." not in body:
                body += ".0"

    if typ in ("E", "F", "G"):
        body = body.upper()

    if z and rzero:
        neg = False

    if neg:
        sign_str = "-"
    elif sign_opt == "+":
        sign_str = "+"
    elif sign_opt == " ":
        sign_str = " "
    else:
        sign_str = ""

    if not finite and fill == "0" and align == "=":
        fill = " "
    if align is None:
        align = ">"

    # Split leading integer digits from the rest.
    i = 0
    while i < len(body) and "0" <= body[i] <= "9":
        i += 1
    mid = body[:i]
    rest = body[i:]

    if group is not None and mid:
        minw = None
        if width is not None and fill == "0" and align == "=":
            minw = width - len(sign_str) - len(rest)
        mid = _group(mid, group, minw)

    total_len = len(sign_str) + len(mid) + len(rest)
    pad = (width or 0) - total_len
    if pad <= 0:
        return sign_str + mid + rest

    if align == "<":
        return sign_str + mid + rest + fill * pad
    if align == ">":
        return fill * pad + sign_str + mid + rest
    if align == "^":
        left = pad // 2
        right = pad - left
        return fill * left + sign_str + mid + rest + fill * right
    # "=" alignment: padding goes between sign and digits
    return sign_str + fill * pad + mid + rest
