import math
import sys

_BIG = 10 ** 2000


def _istr(n):
    # int -> str that avoids the int/str digit limit for huge values
    if n < _BIG:
        return str(n)
    k = (n.bit_length() * 30103 // 100000) // 2
    hi, lo = divmod(n, 10 ** k)
    return _istr(hi) + _istr(lo).zfill(k)


def _rdiv(num, den):
    q, r = divmod(num, den)
    c = 2 * r - den
    if c > 0 or (c == 0 and (q & 1)):
        q += 1
    return q


def _fixed(a, p):
    n, d = a.as_integer_ratio()
    q = _rdiv(n * 10 ** p, d)
    s = _istr(q)
    if p > 0:
        s = s.zfill(p + 1)
        return s[:-p] + '.' + s[-p:]
    return s


def _ge(n, d, k):
    if k >= 0:
        return n >= (10 ** k) * d
    return n * (10 ** (-k)) >= d


def _sci(a, P):
    # P significant digits, exact round-half-even; returns (digits, exponent)
    if a == 0:
        return '0' * P, 0
    n, d = a.as_integer_ratio()
    e = int(math.floor(math.log10(a)))
    while not _ge(n, d, e):
        e -= 1
    while _ge(n, d, e + 1):
        e += 1
    shift = P - 1 - e
    if shift >= 0:
        num = n * 10 ** shift
        den = d
    else:
        num = n
        den = d * 10 ** (-shift)
    q = _rdiv(num, den)
    if q >= 10 ** P:
        e += 1
        q //= 10
    return _istr(q), e


def _repr_digits(a):
    if a == 0:
        return '0', 0
    r = repr(a)
    if 'e' in r:
        mant, ex = r.split('e')
        ex = int(ex)
    else:
        mant, ex = r, 0
    if '.' in mant:
        ip, fp = mant.split('.')
    else:
        ip, fp = mant, ''
    digits = ip + fp
    decpt = len(ip) + ex
    lz = len(digits) - len(digits.lstrip('0'))
    digits = digits[lz:]
    decpt -= lz
    digits = digits.rstrip('0')
    if not digits:
        return '0', 0
    return digits, decpt - 1


def _exp_suffix(e):
    return 'e' + ('-' if e < 0 else '+') + str(abs(e)).zfill(2)


def _build(digits, e, use_exp, alt, addzero):
    if use_exp:
        m = digits[0]
        fr = digits[1:]
        return m + ('.' + fr if (fr or alt) else '') + _exp_suffix(e)
    if e >= 0:
        ip = digits[:e + 1].ljust(e + 1, '0')
        fr = digits[e + 1:]
    else:
        ip = '0'
        fr = '0' * (-e - 1) + digits
    if not fr and addzero:
        fr = '0'
    return ip + ('.' + fr if (fr or alt) else '')


def _group(digits, sep, min_width):
    pieces = []
    remaining = len(digits)
    while True:
        l = min(3, max(max(remaining, min_width), 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        pieces.append('0' * n_zeros + digits[remaining - n_chars:remaining])
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(pieces))


def ffmt(x, spec):
    x = float(x)
    s = spec
    n = len(s)
    i = 0
    fill = ' '
    align = '>'
    fill_spec = False
    align_spec = False
    if n - i >= 2 and s[i + 1] in '<>=^':
        fill = s[i]
        align = s[i + 1]
        fill_spec = align_spec = True
        i += 2
    elif n - i >= 1 and s[i] in '<>=^':
        align = s[i]
        align_spec = True
        i += 1
    sign = ''
    if i < n and s[i] in '+- ':
        sign = s[i]
        i += 1
    noneg0 = False
    if i < n and s[i] == 'z':
        noneg0 = True
        i += 1
    alt = False
    if i < n and s[i] == '#':
        alt = True
        i += 1
    if not fill_spec and i < n and s[i] == '0':
        fill = '0'
        if not align_spec:
            align = '='
        i += 1
    j = i
    while i < n and s[i].isdecimal():
        i += 1
    width = 0
    if i > j:
        width = int(s[j:i])
        if width > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
    grp = ''
    if i < n and s[i] == ',':
        grp = ','
        i += 1
    if i < n and s[i] == '_':
        if grp:
            raise ValueError("Cannot specify both ',' and '_'.")
        grp = '_'
        i += 1
    if i < n and s[i] == ',' and grp == '_':
        raise ValueError("Cannot specify both ',' and '_'.")
    prec = None
    if i < n and s[i] == '.':
        i += 1
        j = i
        while i < n and s[i].isdecimal():
            i += 1
        if i == j:
            raise ValueError("Format specifier missing precision")
        prec = int(s[j:i])
        if prec > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
    if n - i > 1:
        raise ValueError("Invalid format specifier")
    t = s[i] if n - i == 1 else ''
    if t not in ('', 'e', 'E', 'f', 'F', 'g', 'G', 'n', '%'):
        raise ValueError("Unknown format code")
    if grp and t == 'n':
        raise ValueError("Cannot specify ',' with 'n'.")
    if prec is not None and prec > 2147483647:
        raise ValueError("precision too big")

    neg = (not math.isnan(x)) and math.copysign(1.0, x) < 0
    a = abs(x)
    finite = not (math.isnan(x) or math.isinf(x))
    pct = (t == '%')
    if finite and pct:
        a = a * 100.0
        if math.isinf(a):
            finite = False

    if math.isnan(x):
        body = 'nan'
    elif not finite:
        body = 'inf'
    else:
        tl = t.lower() if t != '%' else 'f'
        if tl == 'f':
            p = 6 if prec is None else prec
            body = _fixed(a, p)
            if p == 0 and alt:
                body += '.'
        elif tl == 'e':
            p = 6 if prec is None else prec
            digits, e = _sci(a, p + 1)
            body = _build(digits, e, True, alt, False)
        else:
            if t == '' and prec is None:
                digits, e = _repr_digits(a)
                use_exp = e < -4 or e >= 16
                body = _build(digits, e, use_exp, alt, True)
            else:
                P = 6 if prec is None else prec
                if P == 0:
                    P = 1
                digits, e = _sci(a, P)
                thr = P - 1 if t == '' else P
                use_exp = e < -4 or e >= thr
                if not alt:
                    digits = digits.rstrip('0') or '0'
                body = _build(digits, e, use_exp, alt, t == '')
    if pct:
        body += '%'

    if neg and noneg0 and finite:
        mant = body.split('e')[0]
        if not any(c in '123456789' for c in mant):
            neg = False

    if t in ('E', 'F', 'G'):
        body = body.upper()

    if neg:
        sg = '-'
    elif sign == '+':
        sg = '+'
    elif sign == ' ':
        sg = ' '
    else:
        sg = ''

    k = 0
    while k < len(body) and body[k] in '0123456789':
        k += 1
    digits = body[:k]
    rest = body[k:]
    if digits:
        if fill == '0' and align == '=':
            min_width = width - len(sg) - len(rest)
        else:
            min_width = 0
        grouped = _group(digits, grp, min_width)
    else:
        grouped = ''
    number = grouped + rest
    total = len(sg) + len(number)
    if width > total:
        pad = width - total
        if align == '<':
            return sg + number + fill * pad
        if align == '>':
            return fill * pad + sg + number
        if align == '^':
            left = pad // 2
            return fill * left + sg + number + fill * (pad - left)
        return sg + fill * pad + number
    return sg + number
