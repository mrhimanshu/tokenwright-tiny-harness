import math
import sys

_ALIGN = '<>=^'
_INT_MAX = 2**31 - 1


def _rhe(n, d):
    """Round n/d to the nearest integer, ties to even (n, d >= 0, d > 0)."""
    q, r = divmod(n, d)
    r2 = 2 * r
    if r2 > d or (r2 == d and (q & 1)):
        q += 1
    return q


def _ge_pow10(num, den, e):
    """Return True if num/den >= 10**e."""
    if e >= 0:
        return num >= den * 10 ** e
    return num * 10 ** (-e) >= den


def _sig_digits(v, p):
    """Mode-2 style: p significant digits, trailing zeros stripped."""
    v = abs(v)
    if v == 0.0:
        return '0', 1
    num, den = v.as_integer_ratio()
    e = math.floor(math.log10(v))
    while not _ge_pow10(num, den, e):
        e -= 1
    while _ge_pow10(num, den, e + 1):
        e += 1
    shift = p - 1 - e
    if shift >= 0:
        N = _rhe(num * 10 ** shift, den)
    else:
        N = _rhe(num, den * 10 ** (-shift))
    if N == 10 ** p:
        N //= 10
        e += 1
    digits = str(N).rstrip('0')
    if not digits:
        digits = '0'
    return digits, e + 1


def _fixed_digits(v, p):
    """Mode-3 style: p digits after the point, trailing zeros stripped."""
    v = abs(v)
    num, den = v.as_integer_ratio()
    N = _rhe(num * 10 ** p, den)
    if N == 0:
        return '0', 1
    s = str(N)
    decpt = len(s) - p
    return s.rstrip('0'), decpt


def _repr_digits(v):
    """Shortest round-trip digits, taken from repr()."""
    s = repr(abs(v))
    if 'e' in s:
        m, ex = s.split('e')
        ex = int(ex)
    else:
        m, ex = s, 0
    if '.' in m:
        ip, fp = m.split('.')
    else:
        ip, fp = m, ''
    digits = ip + fp
    decpt = len(ip) + ex
    while digits and digits[0] == '0':
        digits = digits[1:]
        decpt -= 1
    digits = digits.rstrip('0')
    if not digits:
        return '0', 1
    return digits, decpt


def _assemble(digits, decpt, code, precision, add_dot_0, alt):
    L = len(digits)
    vend = L
    use_exp = False
    exp = 0
    if code == 'e':
        use_exp = True
        vend = precision
    elif code == 'f':
        vend = decpt + precision
    elif code == 'g':
        if decpt <= -4 or decpt > (precision - 1 if add_dot_0 else precision):
            use_exp = True
        if alt:
            vend = precision
    elif code == 'r':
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
    if decpt <= 0:
        out.append('0' * (decpt - vstart) + '.' + '0' * (-decpt))
    else:
        out.append('0' * (-vstart))
    if 0 < decpt <= L:
        out.append(digits[:decpt] + '.' + digits[decpt:])
    else:
        out.append(digits)
    if L < decpt:
        out.append('0' * (decpt - L) + '.' + '0' * (vend - decpt))
    else:
        out.append('0' * (vend - L))
    s = ''.join(out)
    if s.endswith('.') and not alt:
        s = s[:-1]
    if use_exp:
        s += 'e' + ('+' if exp >= 0 else '-') + str(abs(exp)).rjust(2, '0')
    return s


def _double_to_string(val, t, prec, alt, add_dot_0, no_neg0):
    if math.isnan(val):
        return 'nan'
    if math.isinf(val):
        return '-inf' if val < 0 else 'inf'
    neg = math.copysign(1.0, val) < 0
    if t == 'e':
        precision = prec + 1
        digits, decpt = _sig_digits(val, precision)
    elif t == 'g':
        if prec == 0:
            prec = 1
        precision = prec
        digits, decpt = _sig_digits(val, precision)
    elif t == 'f':
        precision = prec
        digits, decpt = _fixed_digits(val, precision)
    else:  # 'r'
        precision = 0
        digits, decpt = _repr_digits(val)
    if no_neg0 and neg and digits == '0':
        neg = False
    s = _assemble(digits, decpt, t, precision, add_dot_0, alt)
    return ('-' if neg else '') + s


def _group(digits, min_width, sep):
    remaining = len(digits)
    pos = len(digits)
    if not sep:
        l = max(remaining, min_width, 1)
        nz = max(0, l - remaining)
        return '0' * nz + digits
    parts = []
    while True:
        l = min(3, max(remaining, min_width, 1))
        nz = max(0, l - remaining)
        nc = max(0, min(remaining, l))
        parts.append('0' * nz + digits[pos - nc:pos])
        pos -= nc
        remaining -= nc
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(parts))


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    if spec == '':
        return str(x)
    n = len(spec)
    pos = 0
    fill = ' '
    align = None
    fill_spec = False
    if n >= 2 and spec[1] in _ALIGN:
        fill = spec[0]
        align = spec[1]
        fill_spec = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGN:
        align = spec[0]
        pos = 1
    sign = None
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
    if not fill_spec and pos < n and spec[pos] == '0':
        fill = '0'
        if align is None:
            align = '='
        pos += 1
    if align is None:
        align = '>'
    width = -1
    st = pos
    while pos < n and spec[pos].isdecimal():
        pos += 1
    if pos > st:
        width = int(spec[st:pos])
        if width > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
    sep = None
    if pos < n and spec[pos] == ',':
        sep = ','
        pos += 1
    if pos < n and spec[pos] == '_':
        if sep is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = '_'
        pos += 1
    if pos < n and spec[pos] == ',' and sep == '_':
        raise ValueError("Cannot specify both ',' and '_'.")
    prec = -1
    if pos < n and spec[pos] == '.':
        pos += 1
        st = pos
        while pos < n and spec[pos].isdecimal():
            pos += 1
        if pos == st:
            raise ValueError("Format specifier missing precision")
        prec = int(spec[st:pos])
        if prec > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = spec[pos] if pos < n else ''
    if sep is not None and typ not in ('', 'e', 'f', 'g', 'E', 'G', '%', 'F', 'd'):
        raise ValueError("Cannot specify ',' with '%s'." % typ)
    if typ not in ('', 'e', 'E', 'f', 'F', 'g', 'G', 'n', '%'):
        raise ValueError("Unknown format code '%s' for object of type 'float'" % typ)
    if prec > _INT_MAX:
        raise ValueError("precision too big")

    upper = typ in ('E', 'F', 'G')
    add_dot_0 = False
    pct = False
    t = typ
    if t == '':
        add_dot_0 = True
        t = 'r'
        default = 0
    else:
        default = 6
    if t == 'n':
        t = 'g'
    val = x
    if t == '%':
        t = 'f'
        val = x * 100.0
        pct = True
    if prec < 0:
        prec = default
    elif t == 'r':
        t = 'g'
    t = t.lower()
    buf = _double_to_string(val, t, prec, alt, add_dot_0, no_neg0)
    if upper:
        buf = buf.upper()
    if pct:
        buf += '%'

    sign_char = ''
    body = buf
    if body.startswith('-'):
        sign_char = '-'
        body = body[1:]
    i = 0
    while i < len(body) and body[i] in '0123456789':
        i += 1
    intpart = body[:i]
    rest = body[i:]
    has_dec = rest.startswith('.')
    if has_dec:
        rest = rest[1:]
    if sign == '+':
        sgn = '-' if sign_char else '+'
    elif sign == ' ':
        sgn = '-' if sign_char else ' '
    else:
        sgn = sign_char
    nnd = len(sgn) + (1 if has_dec else 0) + len(rest)
    if fill == '0' and align == '=':
        min_width = width - nnd
    else:
        min_width = 0
    grouped = _group(intpart, min_width, sep) if intpart else ''
    npad = width - (nnd + len(grouped))
    lp = sp = rp = 0
    if npad > 0:
        if align == '<':
            rp = npad
        elif align == '^':
            lp = npad // 2
            rp = npad - lp
        elif align == '=':
            sp = npad
        else:
            lp = npad
    return (fill * lp + sgn + fill * sp + grouped +
            ('.' if has_dec else '') + rest + fill * rp)
