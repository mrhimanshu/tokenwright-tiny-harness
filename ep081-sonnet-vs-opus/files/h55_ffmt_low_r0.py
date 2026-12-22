import math
import sys

# ---------------------------------------------------------------------------
# Format-spec parsing
# ---------------------------------------------------------------------------

_VALID_TYPES = (None, 'e', 'E', 'f', 'F', 'g', 'G', '%', 'n')
_INT_MAX = 2147483647


def _parse(spec):
    n = len(spec)
    i = 0
    fill = ' '
    align = None
    fill_given = False
    if n >= 2 and spec[1] in '<>=^':
        fill = spec[0]
        align = spec[1]
        fill_given = True
        i = 2
    elif n >= 1 and spec[0] in '<>=^':
        align = spec[0]
        i = 1

    sign = ''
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

    zero = False
    if not fill_given and i < n and spec[i] == '0':
        zero = True
        fill = '0'
        if align is None:
            align = '='
        i += 1

    width = None
    j = i
    while j < n and '0' <= spec[j] <= '9':
        j += 1
    if j > i:
        width = int(spec[i:j])
        i = j

    grouping = None
    if i < n and spec[i] in ',_':
        grouping = spec[i]
        i += 1

    precision = None
    if i < n and spec[i] == '.':
        i += 1
        j = i
        while j < n and '0' <= spec[j] <= '9':
            j += 1
        if j == i:
            raise ValueError("Format specifier missing precision")
        precision = int(spec[i:j])
        i = j

    if i == n:
        typ = None
    elif i == n - 1:
        typ = spec[i]
    else:
        raise ValueError("Invalid format specifier")

    if typ not in _VALID_TYPES:
        raise ValueError("Unknown format code '%s' for object of type 'float'" % typ)
    if grouping is not None and typ == 'n':
        raise ValueError("Cannot specify '%s' with 'n'." % grouping)
    if width is not None and width > sys.maxsize:
        raise ValueError("Too many decimal digits in format string")
    if precision is not None and precision > _INT_MAX:
        raise ValueError("precision too big")

    return {
        'fill': fill, 'align': align, 'sign': sign, 'z': z, 'alt': alt,
        'width': width, 'grouping': grouping, 'precision': precision,
        'type': typ,
    }


# ---------------------------------------------------------------------------
# Exact arithmetic helpers
# ---------------------------------------------------------------------------

_BIG = 10 ** 4000


def _istr(n):
    """str() of a non-negative int, safe for huge values."""
    if n < _BIG:
        return str(n)
    hi, lo = divmod(n, _BIG)
    return _istr(hi) + str(lo).rjust(4000, '0')


def _rhe(num, den):
    """Round num/den (non-negative) to nearest integer, ties to even."""
    q, r = divmod(num, den)
    r2 = 2 * r
    if r2 > den or (r2 == den and (q & 1)):
        q += 1
    return q


def _fixed(n, d, p):
    """Value n/d rounded to p decimals; returns (int_digits, frac_digits)."""
    q = _rhe(n * 10 ** p, d)
    s = _istr(q)
    if p > 0:
        s = s.rjust(p + 1, '0')
        return s[:-p], s[-p:]
    return s, ''


def _ge(n, d, k):
    """Return True if n/d >= 10**k."""
    if k >= 0:
        return n >= d * 10 ** k
    return n * 10 ** (-k) >= d


def _dec_exp(n, d, ax):
    """floor(log10(n/d)) computed exactly; ax is the float value (> 0)."""
    e = int(math.floor(math.log10(ax)))
    while not _ge(n, d, e):
        e -= 1
    while _ge(n, d, e + 1):
        e += 1
    return e


def _sig(n, d, P, e):
    """Round n/d (> 0) to P significant digits; e is its decimal exponent.
    Returns (digit_string_of_length_P, possibly_adjusted_exponent)."""
    shift = P - 1 - e
    if shift >= 0:
        num = n * 10 ** shift
        den = d
    else:
        num = n
        den = d * 10 ** (-shift)
    q = _rhe(num, den)
    if q == 10 ** P:
        q //= 10
        e += 1
    return _istr(q), e


def _exp_suffix(e, upper):
    return ('E' if upper else 'e') + ('+' if e >= 0 else '-') + str(abs(e)).rjust(2, '0')


# ---------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------

def _pad_group(ip, sep, L):
    """Insert thousands separators into digit string ip. If zero-padding is
    requested, pad with '0' so that the grouped result has length >= L
    (separators count toward the length)."""
    if not sep:
        return ip.rjust(L, '0') if L > len(ip) else ip
    out = []
    i = len(ip) - 1
    count = 0
    while True:
        if i < 0 and len(out) >= L:
            break
        if count and count % 3 == 0:
            out.append(sep)
        out.append(ip[i] if i >= 0 else '0')
        i -= 1
        count += 1
    return ''.join(reversed(out))


def _sign_char(neg, sgn):
    if neg:
        return '-'
    if sgn == '+':
        return '+'
    if sgn == ' ':
        return ' '
    return ''


def _layout(sign, ip, tail, fill, align, width, grouping):
    if align is None:
        align = '>'
    if align == '=' and fill == '0':
        L = width - len(sign) - len(tail)
        return sign + _pad_group(ip, grouping, L) + tail
    if grouping:
        ip = _pad_group(ip, grouping, 0)
    core = ip + tail
    pad = width - len(sign) - len(core)
    if pad <= 0:
        return sign + core
    if align == '<':
        return sign + core + fill * pad
    if align == '^':
        left = pad // 2
        return fill * left + sign + core + fill * (pad - left)
    if align == '=':
        return sign + fill * pad + core
    return fill * pad + sign + core


# ---------------------------------------------------------------------------
# Public function
# ---------------------------------------------------------------------------

def ffmt(x: float, spec: str) -> str:
    f = _parse(spec)
    x = float(x)
    typ = f['type']
    prec = f['precision']
    alt = f['alt']
    width = f['width'] or 0
    grouping = f['grouping']
    fill = f['fill']
    align = f['align']
    pct = (typ == '%')

    # '%' multiplies by 100 in floating point before formatting.
    y = x * 100.0 if pct else x
    tail_pct = '%' if pct else ''
    if pct:
        typ = 'f'

    # ---- non-finite values ----
    if not math.isfinite(y):
        if math.isnan(y):
            body = 'nan'
            neg = False
        else:
            body = 'inf'
            neg = y < 0
        if typ in ('E', 'F', 'G'):
            body = body.upper()
        if align == '=' and fill == '0':
            fill = ' '
            align = '>'
        return _layout(_sign_char(neg, f['sign']), body, tail_pct,
                       fill, align, width, None)

    # ---- finite values ----
    neg = math.copysign(1.0, y) < 0
    ax = abs(y)
    n, d = ax.as_integer_ratio()

    if typ is None and prec is None:
        # repr()-style: shortest round-trip digits
        if ax == 0:
            D, E = '0', 0
        else:
            s = repr(ax)
            m, _, ex = s.partition('e')
            e10 = int(ex) if ex else 0
            ip0, _, fp0 = m.partition('.')
            D = ip0 + fp0
            E = len(ip0) - 1 + e10
            k = len(D) - len(D.lstrip('0'))
            D = D[k:]
            E -= k
            D = D.rstrip('0')
        if E < -4 or E >= 16:
            ip = D[0]
            frac = D[1:]
            tail = ('.' + frac if (frac or alt) else '') + _exp_suffix(E, False)
        else:
            if E >= 0:
                ip = D[:E + 1].ljust(E + 1, '0')
                frac = D[E + 1:]
            else:
                ip = '0'
                frac = '0' * (-E - 1) + D
            tail = '.' + frac if frac else '.0'

    elif typ == 'f' or typ == 'F':
        p = 6 if prec is None else prec
        ip, fp = _fixed(n, d, p)
        tail = ('.' + fp) if (p > 0 or alt) else ''

    elif typ in ('e', 'E'):
        p = 6 if prec is None else prec
        P = p + 1
        if n == 0:
            digs = '0' * P
            e = 0
        else:
            e = _dec_exp(n, d, ax)
            digs, e = _sig(n, d, P, e)
        ip = digs[0]
        frac = digs[1:]
        tail = ('.' + frac if (p > 0 or alt) else '') + _exp_suffix(e, typ == 'E')

    else:
        # 'g', 'G', 'n', or no type with a precision (behaves like 'g' with
        # at least one digit after the point).
        dot0 = (typ is None)
        P = 6 if prec is None else prec
        if P == 0:
            P = 1
        if n == 0:
            digs = '0' * P
            e = 0
        else:
            e = _dec_exp(n, d, ax)
            digs, e = _sig(n, d, P, e)
        if e < -4 or e >= P:
            frac = digs[1:]
            if not alt:
                frac = frac.rstrip('0')
            ip = digs[0]
            tail = ('.' + frac if (frac or alt) else '') + _exp_suffix(e, typ == 'G')
        else:
            dec = P - 1 - e
            ip, fp = _fixed(n, d, dec)
            if not alt:
                fp = fp.rstrip('0')
            if fp or alt:
                tail = '.' + fp
            elif dot0:
                tail = '.0'
            else:
                tail = ''

    tail = tail + tail_pct

    # Negative zero handling: 'z' coerces a zero result to positive zero.
    is_zero = not any(c in '123456789' for c in (ip + tail.partition('e')[0].partition('E')[0]))
    if f['z'] and is_zero:
        neg = False

    return _layout(_sign_char(neg, f['sign']), ip, tail, fill, align, width, grouping)
