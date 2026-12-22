"""Re-implementation of Python 3.11's format(float, spec) without format machinery."""

import math
import sys
import unicodedata

_INT_MAX = 2**31 - 1


def _getint(s, pos):
    """Mimic CPython's get_integer: accepts Unicode decimal digits."""
    acc = 0
    consumed = 0
    n = len(s)
    while pos < n:
        d = unicodedata.decimal(s[pos], None)
        if d is None:
            break
        if acc > (sys.maxsize - d) // 10:
            raise ValueError("Too many decimal digits in format string")
        acc = acc * 10 + d
        pos += 1
        consumed += 1
    return acc, pos, consumed


def _parse(spec):
    n = len(spec)
    pos = 0
    fill = ' '
    align = None
    fill_spec = False
    align_spec = False

    if n - pos >= 2 and spec[pos + 1] in '<>=^':
        fill = spec[pos]
        align = spec[pos + 1]
        fill_spec = align_spec = True
        pos += 2
    elif n - pos >= 1 and spec[pos] in '<>=^':
        align = spec[pos]
        align_spec = True
        pos += 1

    sign = None
    if pos < n and spec[pos] in '+- ':
        sign = spec[pos]
        pos += 1

    no_neg_0 = False
    if pos < n and spec[pos] == 'z':
        no_neg_0 = True
        pos += 1

    alt = False
    if pos < n and spec[pos] == '#':
        alt = True
        pos += 1

    if not fill_spec and pos < n and spec[pos] == '0':
        fill = '0'
        if not align_spec:
            align = '='
        pos += 1

    width, pos, consumed = _getint(spec, pos)
    if consumed == 0:
        width = -1

    sep = ''
    if pos < n and spec[pos] == ',':
        sep = ','
        pos += 1
    if pos < n and spec[pos] == '_':
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = '_'
        pos += 1
    if pos < n and spec[pos] == ',':
        if sep == '_':
            raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < n and spec[pos] == '.':
        pos += 1
        precision, pos, consumed = _getint(spec, pos)
        if consumed == 0:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = ''
    if n - pos == 1:
        typ = spec[pos]
        pos += 1

    if sep:
        if typ not in ('d', 'e', 'f', 'g', 'E', 'G', '%', 'F', ''):
            raise ValueError("Cannot specify '%s' with '%s'." % (sep, typ))

    if align is None:
        align = '>'
    return fill, align, sign, no_neg_0, alt, width, sep, precision, typ


def _rhe(num, den):
    q, r = divmod(num, den)
    r2 = 2 * r
    if r2 > den or (r2 == den and (q & 1)):
        q += 1
    return q


def _dtoa(v, mode, nd):
    """v >= 0 finite. Returns (digits without trailing zeros, decpt)."""
    if v == 0:
        return '0', 1
    if mode == 0:
        r = repr(v)
        if 'e' in r:
            m, e = r.split('e')
            e = int(e)
        else:
            m, e = r, 0
        if '.' in m:
            ip, fp = m.split('.')
        else:
            ip, fp = m, ''
        ds = ip + fp
        decpt = len(ip) + e
        st = ds.lstrip('0')
        decpt -= len(ds) - len(st)
        ds = st.rstrip('0')
        if not ds:
            return '0', 1
        return ds, decpt
    n, d = v.as_integer_ratio()
    if mode == 3:
        q = _rhe(n * 10 ** nd, d)
        if q == 0:
            return '', -nd
        s = str(q)
        return s.rstrip('0'), len(s) - nd
    # mode 2
    k = math.floor(math.log10(v))

    def ge_pow(kk):  # v >= 10**kk ?
        if kk >= 0:
            return n >= d * 10 ** kk
        return n * 10 ** (-kk) >= d

    while not ge_pow(k):
        k -= 1
    while ge_pow(k + 1):
        k += 1
    t = nd - 1 - k
    if t >= 0:
        q = _rhe(n * 10 ** t, d)
    else:
        q = _rhe(n, d * 10 ** (-t))
    if q == 10 ** nd:
        q = 10 ** (nd - 1)
        k += 1
    s = str(q)
    return s.rstrip('0'), k + 1


def _double_to_string(val, code, prec, alt, add_dot0, no_neg_0):
    upper = code in 'EFG'
    if code != 'r':
        code = code.lower()
    if code == 'e':
        mode = 2
        prec += 1
    elif code == 'f':
        mode = 3
    elif code == 'g':
        mode = 2
        if prec == 0:
            prec = 1
    else:
        mode = 0

    if math.isnan(val):
        return 'NAN' if upper else 'nan'
    neg = math.copysign(1.0, val) < 0
    if math.isinf(val):
        s = 'INF' if upper else 'inf'
        return ('-' if neg else '') + s

    digits, decpt = _dtoa(abs(val), mode, prec)
    if no_neg_0 and neg and all(c == '0' for c in digits):
        neg = False

    dl = len(digits)
    use_exp = False
    vend = dl
    if code == 'e':
        use_exp = True
        vend = prec
    elif code == 'f':
        vend = decpt + prec
    elif code == 'g':
        if decpt <= -4 or decpt > (prec - 1 if add_dot0 else prec):
            use_exp = True
        if alt:
            vend = prec
    else:
        if decpt <= -4 or decpt > 16:
            use_exp = True

    exp = 0
    if use_exp:
        exp = decpt - 1
        decpt = 1
    vstart = decpt - 1 if decpt <= 0 else 0
    if not use_exp and add_dot0:
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    body = '0' * (-vstart) + digits + '0' * max(0, vend - dl)
    i = decpt - vstart
    s = body[:i] + '.' + body[i:]
    if s.endswith('.') and not alt:
        s = s[:-1]
    if use_exp:
        es = str(abs(exp))
        if len(es) < 2:
            es = '0' * (2 - len(es)) + es
        s += ('E' if upper else 'e') + ('-' if exp < 0 else '+') + es
    return ('-' if neg else '') + s


def _group(digits, min_width, sep):
    remaining = len(digits)
    pos = len(digits)
    if not sep:
        l = max(remaining, min_width, 1)
        n_zeros = max(0, l - remaining)
        return '0' * n_zeros + digits
    parts = []
    while True:
        l = min(3, max(remaining, min_width, 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        parts.append('0' * n_zeros + digits[pos - n_chars:pos])
        pos -= n_chars
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(parts))


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    fill, align, sign, no_neg_0, alt, width, sep, precision, typ = _parse(spec)

    if typ not in ('', 'e', 'E', 'f', 'F', 'g', 'G', '%', 'n'):
        raise ValueError(
            "Unknown format code '%s' for object of type 'float'" % typ)
    if precision > _INT_MAX:
        raise ValueError("precision too big")

    add_dot0 = False
    default_prec = 6
    t = typ
    if t == '':
        add_dot0 = True
        t = 'r'
        default_prec = 0
    if t == 'n':
        t = 'g'
    val = x
    add_pct = False
    if t == '%':
        t = 'f'
        val = x * 100.0
        add_pct = True
    prec = precision
    if prec < 0:
        prec = default_prec
    elif t == 'r':
        t = 'g'

    buf = _double_to_string(val, t, prec, alt, add_dot0, no_neg_0)
    if add_pct:
        buf += '%'

    sign_char = ''
    if buf.startswith('-'):
        sign_char = '-'
        buf = buf[1:]
    i = 0
    while i < len(buf) and '0' <= buf[i] <= '9':
        i += 1
    intd = buf[:i]
    rest = buf[i:]
    has_dec = rest.startswith('.')
    if has_dec:
        rest = rest[1:]

    if sign == '+':
        s = '-' if sign_char else '+'
    elif sign == ' ':
        s = '-' if sign_char else ' '
    else:
        s = sign_char

    nondig = len(s) + (1 if has_dec else 0) + len(rest)
    if fill == '0' and align == '=':
        min_width = width - nondig
    else:
        min_width = 0

    grouped = _group(intd, min_width, sep) if intd else ''

    npad = width - (nondig + len(grouped))
    lpad = spad = rpad = 0
    if npad > 0:
        if align == '<':
            rpad = npad
        elif align == '^':
            lpad = npad // 2
            rpad = npad - lpad
        elif align == '=':
            spad = npad
        else:
            lpad = npad

    return (fill * lpad + s + fill * spad + grouped +
            ('.' if has_dec else '') + rest + fill * rpad)
