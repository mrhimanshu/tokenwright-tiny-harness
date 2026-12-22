"""Re-implementation of Python 3.11's float.__format__ without format/decimal."""

import math
import sys
import unicodedata

_MAXSIZE = sys.maxsize
_INT_MAX = 2 ** 31 - 1


def _get_integer(spec, i):
    """Mimic get_integer(): returns (value, new_index, consumed)."""
    acc = 0
    consumed = 0
    n = len(spec)
    while i < n:
        d = unicodedata.decimal(spec[i], None)
        if d is None:
            break
        if acc > (_MAXSIZE - d) // 10:
            raise ValueError("Too many decimal digits in format string")
        acc = acc * 10 + d
        i += 1
        consumed += 1
    return acc, i, consumed


def _parse(spec):
    n = len(spec)
    i = 0
    fill = ' '
    align = None
    fill_spec = False
    align_spec = False
    if n >= 2 and spec[1] in '<>=^':
        fill = spec[0]
        align = spec[1]
        fill_spec = align_spec = True
        i = 2
    elif n >= 1 and spec[0] in '<>=^':
        align = spec[0]
        align_spec = True
        i = 1
    sign = None
    if i < n and spec[i] in '+- ':
        sign = spec[i]
        i += 1
    z = False
    if i < n and spec[i] == 'z':
        z = True
        i += 1
    alt = False
    if i < n and spec[i] == '#':
        alt = True
        i += 1
    if not fill_spec and i < n and spec[i] == '0':
        fill = '0'
        if not align_spec:
            align = '='
        i += 1
    width, i, consumed = _get_integer(spec, i)
    if consumed == 0:
        width = -1
    sep = None
    if i < n and spec[i] == ',':
        sep = ','
        i += 1
    if i < n and spec[i] == '_':
        if sep is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = '_'
        i += 1
    if i < n and spec[i] == ',':
        if sep == '_':
            raise ValueError("Cannot specify both ',' and '_'.")
    prec = None
    if i < n and spec[i] == '.':
        i += 1
        prec, i, consumed = _get_integer(spec, i)
        if consumed == 0:
            raise ValueError("Format specifier missing precision")
    if n - i > 1:
        raise ValueError("Invalid format specifier")
    typ = spec[i] if n - i == 1 else ''
    if sep is not None and typ not in ('d', 'e', 'f', 'g', 'E', 'G', '%', 'F', ''):
        raise ValueError("Cannot specify ',' with '%s'." % typ if False else "Invalid grouping")
    if typ not in ('', 'e', 'E', 'f', 'F', 'g', 'G', 'n', '%'):
        raise ValueError("Unknown format code for object of type 'float'")
    if align is None:
        align = '>'
    return fill, align, sign, z, alt, width, sep, prec, typ


def _rhe(num, den):
    q, r = divmod(num, den)
    r2 = 2 * r
    if r2 > den or (r2 == den and (q & 1)):
        q += 1
    return q


def _digits_repr(x):
    s = repr(abs(x))
    if 'e' in s:
        mant, e = s.split('e')
        e = int(e)
    else:
        mant, e = s, 0
    if '.' in mant:
        ip, fp = mant.split('.')
    else:
        ip, fp = mant, ''
    alld = ip + fp
    decpt = len(ip) + e
    stripped = alld.lstrip('0')
    decpt -= len(alld) - len(stripped)
    stripped = stripped.rstrip('0')
    if not stripped:
        return '0', 1
    return stripped, decpt


def _digits_fixed(x, p):
    n, d = abs(x).as_integer_ratio()
    N = _rhe(n * 10 ** p, d)
    if N == 0:
        return '', -p
    s = str(N)
    decpt = len(s) - p
    return s.rstrip('0'), decpt


def _digits_sig(x, k):
    n, d = abs(x).as_integer_ratio()
    e = len(str(n)) - len(str(d))

    def ge(e):  # n/d >= 10**e
        if e >= 0:
            return n >= d * 10 ** e
        return n * 10 ** (-e) >= d

    while not ge(e):
        e -= 1
    while ge(e + 1):
        e += 1
    s = k - 1 - e
    if s >= 0:
        N = _rhe(n * 10 ** s, d)
    else:
        N = _rhe(n, d * 10 ** (-s))
    if N >= 10 ** k:
        N //= 10
        e += 1
    return str(N).rstrip('0'), e + 1


def _f2s(x, code, p, add_dot0, alt, z, upper):
    if math.isnan(x):
        return 'NAN' if upper else 'nan'
    neg = math.copysign(1.0, x) < 0
    if math.isinf(x):
        return ('-' if neg else '') + ('INF' if upper else 'inf')
    if x == 0:
        digits, decpt = '0', 1
    elif code == 'r':
        digits, decpt = _digits_repr(x)
    elif code == 'f':
        digits, decpt = _digits_fixed(x, p)
    else:
        digits, decpt = _digits_sig(x, p)
    if z and neg and (digits == '' or digits == '0'):
        neg = False

    dlen = len(digits)
    use_exp = False
    vend = dlen
    if code == 'e':
        use_exp = True
        vend = p
    elif code == 'f':
        vend = decpt + p
    elif code == 'g':
        if decpt <= -4 or decpt > (p - 1 if add_dot0 else p):
            use_exp = True
        if alt:
            vend = p
    else:  # 'r'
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
    s = '0' * (-vstart) + digits + '0' * max(0, vend - dlen)
    pos = decpt - vstart
    out = s[:pos] + '.' + s[pos:]
    if out.endswith('.') and not alt:
        out = out[:-1]
    if use_exp:
        es = str(abs(exp))
        if len(es) < 2:
            es = '0' + es
        out += ('E' if upper else 'e') + ('+' if exp >= 0 else '-') + es
    if neg:
        out = '-' + out
    return out


def _group(digits, min_width, sep):
    remaining = len(digits)
    if sep is None:
        l = max(remaining, min_width, 1)
        return '0' * max(0, l - remaining) + digits
    pieces = []
    use_sep = False
    while True:
        l = min(max(remaining, min_width, 1), 3)
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        piece = '0' * n_zeros + digits[remaining - n_chars:remaining]
        if use_sep:
            pieces.append(sep)
        pieces.append(piece)
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1
        use_sep = True
    return ''.join(reversed(pieces))


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    fill, align, sign, z, alt, width, sep, prec, typ = _parse(spec)
    if prec is not None and prec > _INT_MAX:
        raise ValueError("precision too big")
    add_dot0 = False
    t = typ
    if t == '':
        add_dot0 = True
        t = 'r'
        default = 0
    else:
        default = 6
    if t == 'n':
        t = 'g'
    val = x
    pct = False
    if t == '%':
        t = 'f'
        val = val * 100
        pct = True
    if prec is None:
        p = default
    else:
        p = prec
        if t == 'r':
            t = 'g'
    upper = t in 'EFG'
    code = t.lower()
    if code == 'e':
        p += 1
    elif code == 'g' and p == 0:
        p = 1
    buf = _f2s(val, code, p, add_dot0, alt, z, upper)
    if pct:
        buf += '%'

    neg = False
    body = buf
    if body.startswith('-'):
        neg = True
        body = body[1:]
    k = 0
    while k < len(body) and body[k] in '0123456789':
        k += 1
    intpart = body[:k]
    rest = body[k:]
    has_dec = rest.startswith('.')
    remainder = rest[1:] if has_dec else rest

    if sign == '+':
        signstr = '-' if neg else '+'
    elif sign == ' ':
        signstr = '-' if neg else ' '
    else:
        signstr = '-' if neg else ''

    n_non = len(signstr) + (1 if has_dec else 0) + len(remainder)
    if fill == '0' and align == '=':
        min_width = width - n_non
    else:
        min_width = 0
    grouped = _group(intpart, min_width, sep) if intpart else ''
    n_pad = width - (n_non + len(grouped))
    lpad = spad = rpad = 0
    if n_pad > 0:
        if align == '<':
            rpad = n_pad
        elif align == '^':
            lpad = n_pad // 2
            rpad = n_pad - lpad
        elif align == '=':
            spad = n_pad
        else:
            lpad = n_pad
    return (fill * lpad + signstr + fill * spad + grouped +
            ('.' if has_dec else '') + remainder + fill * rpad)
