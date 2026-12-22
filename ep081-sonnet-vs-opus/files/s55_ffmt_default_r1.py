import math


def _round_div(num, den):
    q, r = divmod(num, den)
    t = 2 * r
    if t > den or (t == den and (q & 1)):
        q += 1
    return q


def _ge_pow10(n, d, e):
    # is n/d >= 10**e ?
    if e >= 0:
        return n >= d * 10 ** e
    return n * 10 ** (-e) >= d


def _sig_digits(n, d, p):
    """Return (digit string of length p, decimal exponent) for n/d rounded to p sig digits."""
    if n == 0:
        return '0' * p, 0
    e = int(math.floor((n.bit_length() - d.bit_length()) * 0.30102999566398120))
    while _ge_pow10(n, d, e + 1):
        e += 1
    while not _ge_pow10(n, d, e):
        e -= 1
    k = p - 1 - e
    num, den = n, d
    if k >= 0:
        num *= 10 ** k
    else:
        den *= 10 ** (-k)
    N = _round_div(num, den)
    if N >= 10 ** p:
        e += 1
        N //= 10
    return str(N), e


def _fixed(n, d, prec):
    N = _round_div(n * 10 ** prec, d)
    s = str(N)
    if prec > 0:
        s = s.rjust(prec + 1, '0')
        return s[:-prec], s[-prec:]
    return s, ''


def _exp_str(e):
    return 'e' + ('-' if e < 0 else '+') + str(abs(e)).rjust(2, '0')


def _group(digits, min_width, sep):
    remaining = len(digits)
    pos = len(digits)
    pieces = []
    while True:
        l = min(3, max(remaining, min_width, 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        pieces.append('0' * n_zeros + digits[pos - n_chars:pos])
        pos -= n_chars
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(pieces))


_MAXS = 2 ** 63 - 1


def ffmt(x: float, spec: str) -> str:
    x = float(x)
    n = len(spec)
    pos = 0
    fill = ' '
    align = '>'
    fill_specified = False
    align_specified = False
    if n - pos >= 2 and spec[pos + 1] in '<>=^':
        fill = spec[pos]
        align = spec[pos + 1]
        fill_specified = True
        align_specified = True
        pos += 2
    elif n - pos >= 1 and spec[pos] in '<>=^':
        align = spec[pos]
        align_specified = True
        pos += 1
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
    if not fill_specified and pos < n and spec[pos] == '0':
        fill = '0'
        if not align_specified:
            align = '='
        pos += 1
    # width
    start = pos
    while pos < n and spec[pos].isdecimal():
        pos += 1
    if pos > start:
        width = int(spec[start:pos])
        if width > _MAXS:
            raise ValueError("Too many decimal digits in format string")
    else:
        width = -1
    # grouping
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
    # precision
    precision = -1
    if pos < n and spec[pos] == '.':
        pos += 1
        start = pos
        while pos < n and spec[pos].isdecimal():
            pos += 1
        if pos == start:
            raise ValueError("Format specifier missing precision")
        precision = int(spec[start:pos])
        if precision > _MAXS:
            raise ValueError("Too many decimal digits in format string")
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = ''
    if n - pos == 1:
        typ = spec[pos]
    if typ not in ('', 'e', 'E', 'f', 'F', 'g', 'G', 'n', '%'):
        raise ValueError("Unknown format code")
    if sep and typ == 'n':
        raise ValueError("Cannot specify ',' with 'n'.")

    # ---- formatting ----
    add_pct = False
    val = x
    t = typ
    flag_dot0 = False
    if t == '':
        flag_dot0 = True
        t = 'r'
        default_prec = 0
    else:
        default_prec = 6
    if t == 'n':
        t = 'g'
    if t == '%':
        t = 'f'
        val = val * 100.0
        add_pct = True
    if precision < 0:
        prec = default_prec
    else:
        prec = precision
        if t == 'r':
            t = 'g'
    is_nan = math.isnan(val)
    is_inf = math.isinf(val)
    neg = (not is_nan) and math.copysign(1.0, val) < 0

    if is_nan or is_inf:
        num = 'nan' if is_nan else 'inf'
        nonzero = True
    else:
        ax = abs(val)
        nn, dd = ax.as_integer_ratio()
        exp = ''
        if t == 'r':
            s = repr(ax)
            if 'e' in s:
                mant, ex = s.split('e')
                exp = 'e' + ex
            else:
                mant = s
            if '.' in mant:
                ip, fp = mant.split('.')
            else:
                ip, fp = mant, ''
        elif t in 'fF':
            ip, fp = _fixed(nn, dd, prec)
        elif t in 'eE':
            D, e = _sig_digits(nn, dd, prec + 1)
            ip, fp = D[0], D[1:]
            exp = _exp_str(e)
        else:  # g / G
            p = prec if prec > 0 else 1
            D, e = _sig_digits(nn, dd, p)
            if -4 <= e < p:
                if e >= 0:
                    ip, fp = D[:e + 1], D[e + 1:]
                else:
                    ip, fp = '0', '0' * (-e - 1) + D
                if not alt:
                    fp = fp.rstrip('0')
                if flag_dot0 and fp == '':
                    fp = '0'
            else:
                ip, fp = D[0], D[1:]
                exp = _exp_str(e)
                if not alt:
                    fp = fp.rstrip('0')
        point = bool(fp) or alt
        num = ip + ('.' if point else '') + fp + exp
        nonzero = any(c in '123456789' for c in ip + fp)
    if neg and no_neg_0 and not nonzero:
        neg = False
    if add_pct:
        num += '%'
    if typ in ('E', 'F', 'G'):
        num = num.upper()

    if neg:
        sign_str = '-'
    elif sign == '+':
        sign_str = '+'
    elif sign == ' ':
        sign_str = ' '
    else:
        sign_str = ''

    k = 0
    while k < len(num) and '0' <= num[k] <= '9':
        k += 1
    digits = num[:k]
    rest = num[k:]
    nondigit = len(sign_str) + len(rest)
    if fill == '0' and align == '=':
        min_width = width - nondigit
    else:
        min_width = 0
    if sep and digits:
        grouped = _group(digits, min_width, sep)
    else:
        grouped = digits
    padding = width - (nondigit + len(grouped))
    lpad = rpad = spad = 0
    if padding > 0:
        if align == '<':
            rpad = padding
        elif align == '^':
            lpad = padding // 2
            rpad = padding - lpad
        elif align == '=':
            spad = padding
        else:
            lpad = padding
    return fill * lpad + sign_str + fill * spad + grouped + rest + fill * rpad
