import math
import sys

_MAXSZ = sys.maxsize
_INT_MAX = 2 ** 31 - 1


def _round_div(n, d):
    q, r = divmod(n, d)
    r2 = 2 * r
    if r2 > d or (r2 == d and (q & 1)):
        q += 1
    return q


def _digits_sig(x, n):
    """x > 0 finite; n >= 1 significant digits. Returns (digits, decpt)."""
    a, b = x.as_integer_ratio()
    e = len(str(a)) - len(str(b))
    if e >= 0:
        too_big = a < b * 10 ** e
    else:
        too_big = a * 10 ** (-e) < b
    if too_big:
        e -= 1
    k = n - 1 - e
    if k >= 0:
        num, den = a * 10 ** k, b
    else:
        num, den = a, b * 10 ** (-k)
    q = _round_div(num, den)
    if q == 10 ** n:
        q //= 10
        e += 1
    return str(q).rstrip('0'), e + 1


def _digits_fixed(x, p):
    if x == 0:
        return "0", 1
    a, b = x.as_integer_ratio()
    q = _round_div(a * 10 ** p, b)
    if q == 0:
        return "", -p
    s = str(q)
    return s.rstrip('0'), len(s) - p


def _digits_repr(x):
    s = repr(x)
    if 'e' in s:
        mant, ex = s.split('e')
        ex = int(ex)
    else:
        mant, ex = s, 0
    ip, _, fp = mant.partition('.')
    digits = ip + fp
    decpt = len(ip) + ex
    stripped = digits.lstrip('0')
    decpt -= len(digits) - len(stripped)
    digits = stripped.rstrip('0')
    if not digits:
        return "0", 1
    return digits, decpt


def _group(digits, min_width, sep):
    remaining = len(digits)
    pos = len(digits)
    chunks = []
    while True:
        l = min(3, max(remaining, min_width, 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        chunks.append('0' * n_zeros + digits[pos - n_chars:pos])
        pos -= n_chars
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(chunks))


def _get_integer(spec, pos):
    n = len(spec)
    acc = 0
    start = pos
    while pos < n and spec[pos].isdecimal():
        d = int(spec[pos])
        if acc > (_MAXSZ - d) // 10:
            raise ValueError("Too many decimal digits in format string")
        acc = acc * 10 + d
        pos += 1
    if pos == start:
        return -1, pos
    return acc, pos


def ffmt(x, spec):
    x = float(x)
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
    align_specified = align is not None

    sign = None
    if pos < n and spec[pos] in '+- ':
        sign = spec[pos]
        pos += 1
    zflag = False
    if pos < n and spec[pos] == 'z':
        zflag = True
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
    width, pos = _get_integer(spec, pos)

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

    precision = -1
    if pos < n and spec[pos] == '.':
        pos += 1
        precision, pos = _get_integer(spec, pos)
        if precision == -1:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = ''
    if n - pos == 1:
        typ = spec[pos]
        pos += 1

    if typ not in ('', 'e', 'E', 'f', 'F', 'g', 'G', 'n', '%'):
        raise ValueError("Unknown format code")
    if grouping is not None and typ == 'n':
        raise ValueError("Cannot specify grouping with 'n'")
    if align is None:
        align = '>'
    if precision > _INT_MAX:
        raise ValueError("precision too big")

    # ---- number formatting ----
    t = typ
    dot0 = False
    default_prec = 6
    if t == '':
        dot0 = True
        t = 'r'
        default_prec = 0
    if t == 'n':
        t = 'g'
    add_pct = False
    if t == '%':
        t = 'f'
        x = x * 100.0
        add_pct = True
    prec = precision
    if prec < 0:
        prec = default_prec
    elif t == 'r':
        t = 'g'
    upper = t in 'EFG'
    t = t.lower()

    neg = math.copysign(1.0, x) < 0
    if math.isnan(x) or math.isinf(x):
        if math.isnan(x):
            neg = False
            body = 'nan'
        else:
            body = 'inf'
        if upper:
            body = body.upper()
        if add_pct:
            body += '%'
    else:
        ax = abs(x)
        if t == 'r':
            digits, decpt = _digits_repr(ax)
        elif t == 'e':
            if ax == 0:
                digits, decpt = "0", 1
            else:
                digits, decpt = _digits_sig(ax, prec + 1)
        elif t == 'f':
            digits, decpt = _digits_fixed(ax, prec)
        else:  # g
            if prec == 0:
                prec = 1
            if ax == 0:
                digits, decpt = "0", 1
            else:
                digits, decpt = _digits_sig(ax, prec)
        if neg and zflag and digits in ("", "0"):
            neg = False

        use_exp = False
        vend = len(digits)
        if t == 'e':
            use_exp = True
            vend = prec + 1
        elif t == 'f':
            vend = decpt + prec
        elif t == 'g':
            if decpt <= -4 or decpt > (prec - 1 if dot0 else prec):
                use_exp = True
            if alt:
                vend = prec
        else:  # 'r'
            if decpt <= -4 or decpt > 16:
                use_exp = True
        exp = 0
        if use_exp:
            exp = decpt - 1
            decpt = 1
        vstart = decpt - 1 if decpt <= 0 else 0
        if not use_exp and dot0:
            vend = vend if vend > decpt else decpt + 1
        else:
            vend = vend if vend > decpt else decpt

        out = []
        if decpt <= 0:
            out.append('0' * (decpt - vstart))
            out.append('.')
            out.append('0' * (-decpt))
        else:
            out.append('0' * (-vstart))
        dl = len(digits)
        if 0 < decpt <= dl:
            out.append(digits[:decpt] + '.' + digits[decpt:])
        else:
            out.append(digits)
        if dl < decpt:
            out.append('0' * (decpt - dl))
            out.append('.')
            out.append('0' * max(0, vend - decpt))
        else:
            out.append('0' * max(0, vend - dl))
        body = ''.join(out)
        if body.endswith('.') and not alt:
            body = body[:-1]
        if use_exp:
            body += ('E' if upper else 'e') + ('-' if exp < 0 else '+') + \
                ('%02d' % abs(exp) if False else str(abs(exp)).rjust(2, '0'))
        if add_pct:
            body += '%'

    # ---- split into integer digits / decimal / remainder ----
    i = 0
    while i < len(body) and body[i] in '0123456789':
        i += 1
    int_digits = body[:i]
    has_dec = i < len(body) and body[i] == '.'
    rest = body[i + 1:] if has_dec else body[i:]

    if neg:
        sign_char = '-'
    elif sign in ('+', ' '):
        sign_char = sign
    else:
        sign_char = ''

    n_sign = len(sign_char)
    n_dec = 1 if has_dec else 0
    non_digit = n_sign + n_dec + len(rest)
    if fill == '0' and align == '=':
        min_width = width - non_digit
    else:
        min_width = 0
    if not int_digits:
        grouped = ''
    elif grouping is not None:
        grouped = _group(int_digits, min_width, grouping)
    else:
        grouped = int_digits

    n_padding = width - (non_digit + len(grouped))
    lp = sp = rp = 0
    if n_padding > 0:
        if align == '<':
            rp = n_padding
        elif align == '^':
            lp = n_padding // 2
            rp = n_padding - lp
        elif align == '=':
            sp = n_padding
        else:
            lp = n_padding
    return (fill * lp + sign_char + fill * sp + grouped +
            ('.' if has_dec else '') + rest + fill * rp)
