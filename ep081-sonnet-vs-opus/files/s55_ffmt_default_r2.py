import math


def _round_div(a, b):
    q, r = divmod(a, b)
    r2 = 2 * r
    if r2 > b or (r2 == b and (q & 1)):
        q += 1
    return q


def _sig_digits(n, d, k):
    """Return (k significant digits as str, decimal exponent X) of n/d, correctly rounded."""
    if n == 0:
        return '0' * k, 0
    e = len(str(n)) - len(str(d))
    if e >= 0:
        ge = n >= d * 10 ** e
    else:
        ge = n * 10 ** (-e) >= d
    if not ge:
        e -= 1
    sh = k - 1 - e
    if sh >= 0:
        scaled = _round_div(n * 10 ** sh, d)
    else:
        scaled = _round_div(n, d * 10 ** (-sh))
    if scaled >= 10 ** k:
        e += 1
        scaled //= 10
    return str(scaled), e


def _render(digits, X, use_exp, alt, add_dot_0):
    if use_exp:
        ip = digits[0]
        frac = digits[1:]
        rest = ('.' + frac if (frac or alt) else '')
        rest += 'e' + ('-' if X < 0 else '+') + str(abs(X)).rjust(2, '0')
        return ip, rest
    decpt = X + 1
    if decpt <= 0:
        ip = '0'
        frac = '0' * (-decpt) + digits
    elif len(digits) <= decpt:
        ip = digits + '0' * (decpt - len(digits))
        frac = ''
    else:
        ip = digits[:decpt]
        frac = digits[decpt:]
    if frac:
        rest = '.' + frac
    elif add_dot_0:
        rest = '.0'
    elif alt:
        rest = '.'
    else:
        rest = ''
    return ip, rest


def _group(s, min_width, sep):
    remaining = len(s)
    pos = len(s)
    out = []
    while True:
        l = min(3, max(remaining, min_width, 1))
        n_chars = max(0, min(remaining, l))
        n_zeros = max(0, l - remaining)
        out.append('0' * n_zeros + s[pos - n_chars:pos])
        pos -= n_chars
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(out))


def _repr_digits(ax):
    r = repr(ax)
    if 'e' in r:
        m, ex = r.split('e')
        exp = int(ex)
    else:
        m, exp = r, 0
    if '.' in m:
        ip, fp = m.split('.')
    else:
        ip, fp = m, ''
    alld = ip + fp
    decpt = len(ip) + exp
    stripped = alld.lstrip('0')
    decpt -= len(alld) - len(stripped)
    if not stripped:
        return '0', 0
    stripped = stripped.rstrip('0') or '0'
    return stripped, decpt - 1


def _getint(spec, pos):
    n = len(spec)
    start = pos
    val = 0
    while pos < n and spec[pos].isdecimal():
        val = val * 10 + int(spec[pos])
        pos += 1
    if pos == start:
        return None, pos
    if val > 2 ** 63 - 1:
        raise ValueError("Too many decimal digits in format string")
    return val, pos


def ffmt(x, spec):
    x = float(x)
    if spec == '':
        return repr(x)
    n = len(spec)
    pos = 0
    fill = ' '
    align = None
    fill_spec = False
    if n >= 2 and spec[1] in '<>=^':
        fill = spec[0]
        align = spec[1]
        pos = 2
        fill_spec = True
    elif n >= 1 and spec[0] in '<>=^':
        align = spec[0]
        pos = 1
    sign = '-'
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
        if align is None:
            align = '='
        pos += 1
    if align is None:
        align = '>'
    width, pos = _getint(spec, pos)
    if width is None:
        width = 0
    grouping = None
    if pos < n and spec[pos] == ',':
        grouping = ','
        pos += 1
    if pos < n and spec[pos] == '_':
        if grouping is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = '_'
        pos += 1
    if pos < n and spec[pos] == ',':
        if grouping == '_':
            raise ValueError("Cannot specify both ',' and '_'.")
    precision = None
    if pos < n and spec[pos] == '.':
        pos += 1
        precision, pos = _getint(spec, pos)
        if precision is None:
            raise ValueError("Format specifier missing precision")
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = ''
    if n - pos == 1:
        typ = spec[pos]
        if typ not in 'eEfFgGn%':
            raise ValueError("Unknown format code")
    if typ == 'n' and grouping is not None:
        raise ValueError("Cannot specify ',' with 'n'.")
    if precision is not None and precision > 2 ** 31 - 1:
        raise ValueError("precision too big")

    if typ == '%':
        x = x * 100.0
    nan = x != x
    inf = math.isinf(x)
    neg = (not nan) and math.copysign(1.0, x) < 0
    ax = abs(x)
    lt = typ.lower()

    if nan or inf:
        ip = ''
        rest = 'nan' if nan else 'inf'
    else:
        nn, dd = ax.as_integer_ratio()
        if lt in ('f', '%'):
            p = 6 if precision is None else precision
            scaled = _round_div(nn * 10 ** p, dd)
            s = str(scaled).rjust(p + 1, '0')
            if p:
                ip = s[:-p]
                rest = '.' + s[-p:]
            else:
                ip = s
                rest = '.' if alt else ''
        elif lt == 'e':
            p = 6 if precision is None else precision
            digits, X = _sig_digits(nn, dd, p + 1)
            ip, rest = _render(digits, X, True, alt, False)
        elif lt in ('g', 'n'):
            p = 6 if precision is None else precision
            if p == 0:
                p = 1
            digits, X = _sig_digits(nn, dd, p)
            use_exp = X < -4 or X >= p
            if not alt:
                digits = digits.rstrip('0') or '0'
            ip, rest = _render(digits, X, use_exp, alt, False)
        else:
            # no type
            if precision is None:
                digits, X = _repr_digits(ax)
                use_exp = X < -4 or X >= 16
                ip, rest = _render(digits, X, use_exp, alt, True)
            else:
                p = precision if precision > 0 else 1
                digits, X = _sig_digits(nn, dd, p)
                use_exp = X < -4 or X >= p
                if not alt:
                    digits = digits.rstrip('0') or '0'
                ip, rest = _render(digits, X, use_exp, alt, True)
        if neg and no_neg_0:
            mant = (ip + rest).split('e')[0]
            if not any(c in '123456789' for c in mant):
                neg = False
    if typ == '%':
        rest += '%'

    if neg:
        sgn = '-'
    elif sign == '+':
        sgn = '+'
    elif sign == ' ':
        sgn = ' '
    else:
        sgn = ''

    if fill == '0' and align == '=':
        min_width = width - (len(sgn) + len(rest))
    else:
        min_width = 0
    if ip and grouping:
        gdigits = _group(ip, min_width, grouping)
    else:
        gdigits = ip

    if typ in ('E', 'F', 'G'):
        gdigits = gdigits.upper()
        rest = rest.upper()

    total_len = len(sgn) + len(gdigits) + len(rest)
    pad = width - total_len
    if pad <= 0:
        return sgn + gdigits + rest
    if align == '<':
        return sgn + gdigits + rest + fill * pad
    if align == '^':
        left = pad // 2
        return fill * left + sgn + gdigits + rest + fill * (pad - left)
    if align == '=':
        return sgn + fill * pad + gdigits + rest
    return fill * pad + sgn + gdigits + rest
