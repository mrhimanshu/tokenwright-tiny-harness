import math
import sys
import unicodedata

_ALIGN = '<>=^'
_TYPES = ('', 'e', 'E', 'f', 'F', 'g', 'G', '%', 'n')


def _istr(n):
    # Integer to decimal string without hitting the int->str digit limit.
    if n.bit_length() < 3000:
        return str(n)
    h = int(n.bit_length() * 0.30103) // 2
    hi, lo = divmod(n, 10 ** h)
    return _istr(hi) + _istr(lo).zfill(h)


def _get_int(spec, pos):
    n = len(spec)
    val = 0
    cnt = 0
    while pos < n and spec[pos].isdecimal():
        try:
            dv = unicodedata.decimal(spec[pos])
        except (TypeError, ValueError):
            break
        val = val * 10 + dv
        if val > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
        cnt += 1
    return val, pos, cnt


def _parse(spec):
    n = len(spec)
    pos = 0
    fill = ' '
    align = None
    fill_spec = False
    align_spec = False
    if n >= 2 and spec[1] in _ALIGN:
        fill = spec[0]
        align = spec[1]
        fill_spec = align_spec = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGN:
        align = spec[0]
        align_spec = True
        pos = 1
    sign = None
    if pos < n and spec[pos] in '+- ':
        sign = spec[pos]
        pos += 1
    z = False
    if pos < n and spec[pos] == 'z':
        z = True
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
    if align is None:
        align = '>'
    width, pos, cnt = _get_int(spec, pos)
    if cnt == 0:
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
        precision, pos, cnt = _get_int(spec, pos)
        if cnt == 0:
            raise ValueError("Format specifier missing precision")
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = spec[pos] if pos < n else ''
    if sep:
        if typ not in ('d', 'e', 'f', 'g', 'E', 'G', '%', 'F', ''):
            raise ValueError("Cannot specify '%s' with '%s'." % (sep, typ))
    if typ not in _TYPES:
        raise ValueError("Unknown format code for object of type 'float'")
    if precision > 2147483647:
        raise ValueError("precision too big")
    return fill, align, sign, z, alt, width, sep, precision, typ


def _round_scaled(n, d, s):
    if s >= 0:
        num = n * 10 ** s
        den = d
    else:
        num = n
        den = d * 10 ** (-s)
    q, r = divmod(num, den)
    r2 = 2 * r
    if r2 > den or (r2 == den and (q & 1)):
        q += 1
    return q


def _decpt(n, d, a):
    def ge(k):
        if k >= 0:
            return n >= d * 10 ** k
        return n * 10 ** (-k) >= d
    e = math.floor(math.log10(a)) + 1
    while not ge(e - 1):
        e -= 1
    while ge(e):
        e += 1
    return e


def _mode2(a, k):
    n, d = a.as_integer_ratio()
    decpt = _decpt(n, d, a)
    N = _round_scaled(n, d, k - decpt)
    if N >= 10 ** k:
        N //= 10
        decpt += 1
    return _istr(N).rstrip('0'), decpt


def _mode3(a, p):
    n, d = a.as_integer_ratio()
    N = _round_scaled(n, d, p)
    if N == 0:
        return '', -p
    s = _istr(N)
    return s.rstrip('0'), len(s) - p


def _mode0(a):
    r = repr(a)
    if 'e' in r:
        m, e = r.split('e')
        e = int(e)
    else:
        m, e = r, 0
    if '.' in m:
        ip, fp = m.split('.')
    else:
        ip, fp = m, ''
    digs = ip + fp
    decpt = len(ip) + e
    st = digs.lstrip('0')
    decpt -= len(digs) - len(st)
    return st.rstrip('0'), decpt


def _short(digits, decpt, code, precision, alt, add_dot_0, upper):
    dlen = len(digits)
    vend = dlen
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
        vend = max(vend, decpt + 1)
    else:
        vend = max(vend, decpt)

    def ch(i):
        return digits[i] if 0 <= i < dlen else '0'
    left = ''.join(ch(i) for i in range(vstart, decpt))
    right = ''.join(ch(i) for i in range(decpt, vend))
    out = left + '.' + right
    if not right and not alt:
        out = left
    if use_exp:
        out += 'E' if upper else 'e'
        out += ('+' if exp >= 0 else '-') + str(abs(exp)).zfill(2)
    return out


def _group(digs, min_width, sep, glen):
    parts = []
    remaining = len(digs)
    pos = len(digs)
    use_sep = False
    seplen = len(sep)
    broken = False
    if glen:
        while True:
            l = min(glen, max(remaining, min_width, 1))
            nz = max(0, l - remaining)
            nc = max(0, min(remaining, l))
            if use_sep:
                parts.append(sep)
            parts.append(digs[pos - nc:pos])
            parts.append('0' * nz)
            pos -= nc
            use_sep = True
            remaining -= nc
            min_width -= l
            if remaining <= 0 and min_width <= 0:
                broken = True
                break
            min_width -= seplen
    if not broken:
        l = max(remaining, min_width, 1)
        nz = max(0, l - remaining)
        nc = max(0, min(remaining, l))
        if use_sep:
            parts.append(sep)
        parts.append(digs[pos - nc:pos])
        parts.append('0' * nz)
    return ''.join(reversed(parts))


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    fill, align, sign, z, alt, width, sep, precision, typ = _parse(spec)

    add_dot_0 = False
    if typ == '':
        add_dot_0 = True
        code = 'r'
        default_prec = 0
    else:
        code = typ
        default_prec = 6
    if code == 'n':
        code = 'g'
    val = x
    pct = False
    if code == '%':
        code = 'f'
        val = x * 100
        pct = True
    if precision < 0:
        precision = default_prec
    elif code == 'r':
        code = 'g'
    upper = code in 'EFG'
    code = code.lower()

    if code == 'e':
        precision += 1
    elif code == 'g':
        if precision == 0:
            precision = 1

    if math.isnan(val):
        body = 'NAN' if upper else 'nan'
        neg = False
    elif math.isinf(val):
        body = 'INF' if upper else 'inf'
        neg = val < 0
    else:
        neg = math.copysign(1.0, val) < 0
        a = abs(val)
        if a == 0:
            digs, decpt = '0', 1
        elif code == 'r':
            digs, decpt = _mode0(a)
        elif code == 'f':
            digs, decpt = _mode3(a, precision)
        else:
            digs, decpt = _mode2(a, precision)
        if z and neg and (digs == '' or digs == '0'):
            neg = False
        body = _short(digs, decpt, code, precision, alt, add_dot_0, upper)
    if pct:
        body += '%'

    i = 0
    while i < len(body) and body[i] in '0123456789':
        i += 1
    intpart = body[:i]
    rest = body[i:]
    has_dec = rest.startswith('.')
    if has_dec:
        rest = rest[1:]

    if sign == '+':
        sign_str = '-' if neg else '+'
    elif sign == ' ':
        sign_str = '-' if neg else ' '
    else:
        sign_str = '-' if neg else ''

    n_non = len(sign_str) + (1 if has_dec else 0) + len(rest)
    if fill == '0' and align == '=':
        min_width = width - n_non
    else:
        min_width = 0
    if intpart:
        grouped = _group(intpart, min_width, sep, 3 if sep else 0)
    else:
        grouped = ''
    npad = width - (n_non + len(grouped))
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
    return (fill * lpad + sign_str + fill * spad + grouped +
            ('.' if has_dec else '') + rest + fill * rpad)
