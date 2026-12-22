import math


def _parse_spec(spec):
    """Parse a float format spec the way CPython 3.11 does.

    Returns (fill, align, sign, no_neg0, alt, width, thousands, precision, ftype).
    Raises ValueError for any spec that CPython rejects.
    """
    if not isinstance(spec, str):
        raise ValueError("format spec must be a string")
    n = len(spec)
    pos = 0
    fill = ' '
    align = None
    fill_specified = False

    if n >= 2 and spec[1] in '<>=^':
        fill = spec[0]
        align = spec[1]
        fill_specified = True
        pos = 2
    elif n >= 1 and spec[0] in '<>=^':
        align = spec[0]
        pos = 1

    sign = '-'
    if pos < n and spec[pos] in '+- ':
        sign = spec[pos]
        pos += 1

    no_neg0 = False
    if pos < n and spec[pos] == 'z':
        no_neg0 = True
        pos += 1

    alt = False
    if pos < n and spec[pos] == '#':
        alt = True
        pos += 1

    # '0' flag: only when no explicit fill was given.
    if not fill_specified and pos < n and spec[pos] == '0':
        fill = '0'
        if align is None:
            align = '='
        pos += 1

    width = None
    start = pos
    while pos < n and '0' <= spec[pos] <= '9':
        pos += 1
    if pos > start:
        width = int(spec[start:pos])

    thousands = None
    if pos < n and spec[pos] in ',_':
        thousands = spec[pos]
        pos += 1
        if pos < n and spec[pos] in ',_':
            # Both ',' and '_' given, or a repeated separator: always an error.
            raise ValueError("invalid grouping option in format spec")

    precision = None
    if pos < n and spec[pos] == '.':
        pos += 1
        start = pos
        while pos < n and '0' <= spec[pos] <= '9':
            pos += 1
        if pos == start:
            raise ValueError("Format specifier missing precision")
        precision = int(spec[start:pos])

    rest = spec[pos:]
    if len(rest) > 1:
        raise ValueError("Invalid format specifier")
    ftype = rest if rest else None
    if ftype is not None and ftype not in 'eEfFgG%n':
        raise ValueError("Unknown format code %r for float" % ftype)
    if thousands is not None and ftype == 'n':
        raise ValueError("Cannot specify a grouping option with type 'n'")

    return (fill, align, sign, no_neg0, alt, width, thousands, precision, ftype)


def _rhe(num, den):
    """Round num/den (non-negative ints, den > 0) to nearest, ties to even."""
    q, r = divmod(num, den)
    t = 2 * r
    if t > den or (t == den and (q & 1)):
        q += 1
    return q


def _ge_pow10(n, d, k):
    """True iff n/d >= 10**k (exact)."""
    if k >= 0:
        return n >= d * 10 ** k
    return n * 10 ** (-k) >= d


def _sig(n, d, v, P):
    """Round v = n/d (> 0) to P significant digits.

    Returns (digits, X) where digits is a string of exactly P digits and
    v ~= digits[0].digits[1:] * 10**X.
    """
    X = int(math.floor(math.log10(v)))
    while not _ge_pow10(n, d, X):
        X -= 1
    while _ge_pow10(n, d, X + 1):
        X += 1
    shift = P - 1 - X
    if shift >= 0:
        q = _rhe(n * 10 ** shift, d)
    else:
        q = _rhe(n, d * 10 ** (-shift))
    if q == 10 ** P:
        q = 10 ** (P - 1)
        X += 1
    return str(q), X


def _repr_digits(v):
    """Shortest round-trip digits of v > 0 (from repr). Returns (D, X)."""
    r = repr(v)
    if 'e' in r:
        mant, ex = r.split('e')
        E = int(ex)
    else:
        mant = r
        E = 0
    intp, _, fracp = mant.partition('.')
    digits = intp + fracp
    stripped = digits.lstrip('0')
    z = len(digits) - len(stripped)
    D = stripped.rstrip('0')
    X = len(intp) - 1 - z + E
    return D, X


def _expo(X, ch):
    sgn = '-' if X < 0 else '+'
    return ch + sgn + str(abs(X)).rjust(2, '0')


def _split_fixed(s, X):
    """Split significant digits s (leading digit at 10**X) into int and frac parts."""
    if X >= 0:
        s2 = s.ljust(X + 1, '0')
        return s2[:X + 1], s2[X + 1:]
    return '0', '0' * (-X - 1) + s


def _group(digits, min_width, sep):
    """Insert thousands separators into digits, following CPython's algorithm
    (including how the minimum width for zero padding interacts with separators)."""
    out = []
    remaining = len(digits)
    mw = min_width
    while True:
        l = min(3, max(remaining, mw, 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        piece = '0' * n_zeros + digits[remaining - n_chars:remaining]
        out.append(piece)
        remaining -= n_chars
        mw -= l
        if remaining <= 0 and mw <= 0:
            break
        mw -= 1
        out.append(sep)
    return ''.join(reversed(out))


def ffmt(x: float, spec: str) -> str:
    """Return format(x, spec) for a float x, matching CPython 3.11."""
    x = float(x)
    (fill, align, sign, no_neg0, alt, width,
     thousands, precision, ftype) = _parse_spec(spec)

    upper = ftype in ('E', 'F', 'G')

    if ftype == '%':
        x = x * 100.0

    neg = math.copysign(1.0, x) < 0.0

    # Determine the formatting mode and parameters.
    add0 = False
    P = 0
    p = 0
    if ftype is None:
        if precision is None:
            mode = 'r'
            add0 = True
        else:
            mode = 'g'
            add0 = True
            P = precision if precision else 1
    elif ftype in ('g', 'G', 'n'):
        mode = 'g'
        P = 6 if precision is None else (precision if precision else 1)
    elif ftype in ('e', 'E'):
        mode = 'e'
        p = 6 if precision is None else precision
    elif ftype in ('f', 'F', '%'):
        mode = 'f'
        p = 6 if precision is None else precision
    else:  # pragma: no cover - guarded by parser
        raise ValueError("Unknown format code")

    is_nan = x != x
    is_inf = math.isinf(x)

    if is_nan or is_inf:
        intp = ''
        rest = 'nan' if is_nan else 'inf'
        if upper:
            rest = rest.upper()
        is_zero = False
    else:
        v = abs(x)
        if v == 0.0:
            n, d = 0, 1
        else:
            n, d = v.as_integer_ratio()

        if mode == 'f':
            q = _rhe(n * 10 ** p, d)
            s = str(q).rjust(p + 1, '0')
            intp = s[:len(s) - p]
            fracp = s[len(s) - p:] if p else ''
            rest = ('.' + fracp) if (p or alt) else ''
            is_zero = (q == 0)

        elif mode == 'e':
            PP = p + 1
            if v == 0.0:
                s, X = '0' * PP, 0
            else:
                s, X = _sig(n, d, v, PP)
            intp = s[0]
            fracp = s[1:]
            rest = ('.' + fracp if (fracp or alt) else '') + \
                   _expo(X, 'E' if upper else 'e')
            is_zero = (v == 0.0)

        elif mode == 'g':
            if v == 0.0:
                s, X = '0' * P, 0
            else:
                s, X = _sig(n, d, v, P)
            T = P - 1 if add0 else P
            if X < -4 or X > T:
                s2 = s if alt else (s.rstrip('0') or s[0])
                intp = s2[0]
                fracp = s2[1:]
                rest = ('.' + fracp if (fracp or alt) else '') + \
                       _expo(X, 'E' if upper else 'e')
            else:
                intp, fracp = _split_fixed(s, X)
                if not alt:
                    fracp = fracp.rstrip('0')
                if add0 and fracp == '':
                    fracp = '0'
                rest = ('.' + fracp) if (fracp or alt) else ''
            is_zero = (v == 0.0)

        else:  # mode == 'r'
            if v == 0.0:
                D, X = '0', 0
            else:
                D, X = _repr_digits(v)
            if X < -4 or X >= 16:
                intp = D[0]
                fracp = D[1:]
                rest = ('.' + fracp if (fracp or alt) else '') + _expo(X, 'e')
            else:
                intp, fracp = _split_fixed(D, X)
                if add0 and fracp == '':
                    fracp = '0'
                rest = ('.' + fracp) if (fracp or alt) else ''
            is_zero = (v == 0.0)

    if ftype == '%':
        rest += '%'

    if no_neg0 and is_zero:
        neg = False

    if neg:
        sc = '-'
    elif sign == '+':
        sc = '+'
    elif sign == ' ':
        sc = ' '
    else:
        sc = ''

    if width is None:
        width = 0
    if align is None:
        align = '>'

    zero_pad = (fill == '0' and align == '=')

    if thousands and intp:
        mw = max(0, width - len(sc) - len(rest)) if zero_pad else 0
        intp = _group(intp, mw, thousands)

    body = intp + rest
    pad = max(0, width - len(sc) - len(body))

    if align == '<':
        return sc + body + fill * pad
    if align == '^':
        left = pad // 2
        return fill * left + sc + body + fill * (pad - left)
    if align == '=':
        return sc + fill * pad + body
    return fill * pad + sc + body
