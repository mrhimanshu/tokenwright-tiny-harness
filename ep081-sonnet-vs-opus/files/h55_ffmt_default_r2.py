import math


# ---------------------------------------------------------------------------
# Format-specification parsing
# ---------------------------------------------------------------------------

_ALIGN_CHARS = "<>=^"
_TYPE_CHARS = "eEfFgG%n"


def _parse_spec(spec):
    """Parse a float format spec; raise ValueError on invalid specs."""
    s = spec
    n = len(s)
    i = 0

    fill = " "
    align = None
    fill_given = False
    if n >= 2 and s[1] in _ALIGN_CHARS:
        fill = s[0]
        align = s[1]
        fill_given = True
        i = 2
    elif n >= 1 and s[0] in _ALIGN_CHARS:
        align = s[0]
        i = 1

    sign = None
    if i < n and s[i] in "+- ":
        sign = s[i]
        i += 1

    z = False
    if i < n and s[i] == "z":
        z = True
        i += 1

    alt = False
    if i < n and s[i] == "#":
        alt = True
        i += 1

    if not fill_given and i < n and s[i] == "0":
        fill = "0"
        if align is None:
            align = "="
        i += 1

    width = None
    j = i
    while i < n and "0" <= s[i] <= "9":
        i += 1
    if i > j:
        width = int(s[j:i])

    sep = None
    if i < n and s[i] in ",_":
        sep = s[i]
        i += 1
    if i < n and s[i] in ",_":
        raise ValueError("Cannot specify both ',' and '_'.")

    prec = None
    if i < n and s[i] == ".":
        i += 1
        j = i
        while i < n and "0" <= s[i] <= "9":
            i += 1
        if i == j:
            raise ValueError("Format specifier missing precision")
        prec = int(s[j:i])

    rest = s[i:]
    if len(rest) > 1:
        raise ValueError("Invalid format specifier")
    typ = rest if rest else None
    if typ is not None and typ not in _TYPE_CHARS:
        raise ValueError("Unknown format code %r for object of type 'float'" % typ)
    if typ == "n" and sep is not None:
        raise ValueError("Cannot specify '%s' with 'n'." % sep)

    return fill, align, sign, z, alt, width, sep, prec, typ


# ---------------------------------------------------------------------------
# Exact decimal helpers (all arithmetic on integers / exact ratios)
# ---------------------------------------------------------------------------

def _round_half_even_div(n, d):
    """Round n/d (n >= 0, d > 0) to nearest integer, ties to even."""
    q, r = divmod(n, d)
    r2 = 2 * r
    if r2 > d or (r2 == d and (q & 1)):
        q += 1
    return q


def _cmp_pow10(n, d, k):
    """Compare n/d with 10**k (n, d > 0). Returns -1, 0 or 1."""
    if k >= 0:
        lhs, rhs = n, d * 10 ** k
    else:
        lhs, rhs = n * 10 ** (-k), d
    return (lhs > rhs) - (lhs < rhs)


def _decimal_exponent(n, d):
    """floor(log10(n/d)) computed exactly, for n, d > 0."""
    e = int(math.floor(math.log10(n) - math.log10(d)))
    while _cmp_pow10(n, d, e) < 0:
        e -= 1
    while _cmp_pow10(n, d, e + 1) >= 0:
        e += 1
    return e


def _sig_digits(n, d, P):
    """
    Round positive n/d to P significant digits (half-even on exact value).
    Returns (S, decpt) with len(S) == P and value ~= 0.S * 10**decpt.
    """
    e = _decimal_exponent(n, d)
    k = P - 1 - e
    if k >= 0:
        N = _round_half_even_div(n * 10 ** k, d)
    else:
        N = _round_half_even_div(n, d * 10 ** (-k))
    if N == 10 ** P:
        N //= 10
        e += 1
    return str(N), e + 1


def _sig_or_zero(a, P):
    if a == 0:
        return "0" * P, 1
    n, d = a.as_integer_ratio()
    return _sig_digits(n, d, P)


def _fixed_parts(n, d, p):
    """Round n/d to p decimals (half-even). Returns (int_part, frac_part)."""
    N = _round_half_even_div(n * 10 ** p, d)
    s = str(N).rjust(p + 1, "0")
    if p == 0:
        return s, ""
    return s[:-p], s[-p:]


def _shortest_digits(a):
    """Shortest round-tripping digits of positive finite float a (via repr)."""
    r = repr(a)
    if "e" in r:
        m, ex_s = r.split("e")
        ex = int(ex_s)
    else:
        m, ex = r, 0
    if "." in m:
        ip, fp = m.split(".")
    else:
        ip, fp = m, ""
    digits = ip + fp
    decpt = len(ip) + ex
    stripped = digits.lstrip("0")
    decpt -= len(digits) - len(stripped)
    digits = stripped.rstrip("0")
    if not digits:
        return "0", 1
    return digits, decpt


# ---------------------------------------------------------------------------
# Body builders
# ---------------------------------------------------------------------------

def _exp_suffix(e):
    return "e" + ("-" if e < 0 else "+") + str(abs(e)).rjust(2, "0")


def _general_body(S, decpt, exp_cut, add_dot0, alt):
    """
    General ('g'-like) layout of digit string S (value 0.S * 10**decpt).
    Exponent notation is used when decpt <= -4 or decpt > exp_cut.
    """
    if decpt <= -4 or decpt > exp_cut:
        mant = S[0]
        if len(S) > 1 or alt:
            mant += "." + S[1:]
        return mant + _exp_suffix(decpt - 1)

    if decpt <= 0:
        ip = "0"
        fp = "0" * (-decpt) + S
    elif decpt >= len(S):
        ip = S + "0" * (decpt - len(S))
        fp = ""
    else:
        ip = S[:decpt]
        fp = S[decpt:]

    if fp:
        return ip + "." + fp
    if add_dot0:
        return ip + ".0"
    if alt:
        return ip + "."
    return ip


def _group_min(D, minw, sep):
    """
    Insert separators every 3 digits from the right. If the result would be
    shorter than minw, leading zeros are added (separators count toward the
    width), as CPython does for zero-padded grouped numbers.
    """
    n = len(D)
    while n + (n - 1) // 3 < minw:
        n += 1
    D = D.rjust(n, "0")
    out = []
    for i, ch in enumerate(reversed(D)):
        if i and i % 3 == 0:
            out.append(sep)
        out.append(ch)
    return "".join(reversed(out))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def ffmt(x: float, spec: str) -> str:
    fill, align, sign, z, alt, width, sep, prec, typ = _parse_spec(spec)

    x = float(x)
    if math.isnan(x):
        neg = False
    else:
        neg = math.copysign(1.0, x) < 0
    a = abs(x)

    suffix = ""
    upper = typ in ("E", "F", "G")

    if math.isnan(a) or math.isinf(a):
        finite = False
        body = "nan" if math.isnan(a) else "inf"
        if typ == "%":
            suffix = "%"
    else:
        finite = True
        if typ is None:
            if prec is None:
                if a == 0:
                    S, decpt = "0", 1
                else:
                    S, decpt = _shortest_digits(a)
                body = _general_body(S, decpt, 16, True, alt)
            else:
                P = prec if prec else 1
                S, decpt = _sig_or_zero(a, P)
                if not alt:
                    S = S.rstrip("0") or "0"
                body = _general_body(S, decpt, P - 1, True, alt)
        elif typ in ("g", "G", "n"):
            if prec is None:
                P = 6
            else:
                P = prec if prec else 1
            S, decpt = _sig_or_zero(a, P)
            if not alt:
                S = S.rstrip("0") or "0"
            body = _general_body(S, decpt, P, False, alt)
        elif typ in ("e", "E"):
            p = 6 if prec is None else prec
            S, decpt = _sig_or_zero(a, p + 1)
            mant = S[0]
            if p > 0 or alt:
                mant += "." + S[1:]
            body = mant + _exp_suffix(decpt - 1)
        else:  # 'f', 'F', '%'
            if typ == "%":
                a = a * 100.0
                suffix = "%"
            p = 6 if prec is None else prec
            n, d = a.as_integer_ratio()
            ip, fp = _fixed_parts(n, d, p)
            if p > 0:
                body = ip + "." + fp
            elif alt:
                body = ip + "."
            else:
                body = ip

    # 'z' option: negative zero (after rounding) becomes positive zero
    is_zero = finite and all(c in "0." for c in body.split("e")[0])
    if z and neg and is_zero:
        neg = False

    if upper:
        body = body.upper()

    if neg:
        sgn = "-"
    elif sign == "+":
        sgn = "+"
    elif sign == " ":
        sgn = " "
    else:
        sgn = ""

    # Split integer part from the remainder (decimal point / exponent)
    idx = len(body)
    for i, c in enumerate(body):
        if c in ".eE":
            idx = i
            break
    ip = body[:idx]
    rest = body[idx:]

    W = width if width is not None else 0

    if fill == "0" and align == "=":
        minw = W - len(sgn) - len(rest) - len(suffix)
        if finite and sep is not None:
            ipg = _group_min(ip, minw, sep)
        else:
            ipg = ip.rjust(minw, "0")
        return sgn + ipg + rest + suffix

    if finite and sep is not None:
        ipg = _group_min(ip, 0, sep)
    else:
        ipg = ip

    core = ipg + rest + suffix
    total = len(sgn) + len(core)
    pad = W - total
    if pad <= 0:
        return sgn + core

    if align == "=":
        return sgn + fill * pad + core
    if align == "<":
        return sgn + core + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + sgn + core + fill * (pad - left)
    # default '>'
    return fill * pad + sgn + core
