def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    n = len(spec)
    pos = 0
    fill = ' '
    align = '>'
    align_specified = False
    fill_specified = False
    sign = ''
    alternate = False
    width = -1
    thousands = ''   # '', ',', '_'
    precision = -1
    typ = 'd'
    no_neg_0 = False

    def is_align(c):
        return c in '<>=^'

    if n - pos >= 2 and is_align(spec[pos + 1]):
        fill = spec[pos]
        align = spec[pos + 1]
        fill_specified = True
        align_specified = True
        pos += 2
    elif n - pos >= 1 and is_align(spec[pos]):
        align = spec[pos]
        align_specified = True
        pos += 1

    if pos < n and spec[pos] in '+- ':
        sign = spec[pos]
        pos += 1

    if pos < n and spec[pos] == 'z':
        no_neg_0 = True
        pos += 1

    if pos < n and spec[pos] == '#':
        alternate = True
        pos += 1

    if not fill_specified and pos < n and spec[pos] == '0':
        fill = '0'
        if not align_specified:
            align = '='
        pos += 1

    def get_int(p):
        start = p
        while p < n and spec[p].isdecimal():
            p += 1
        if p == start:
            return -2, p  # nothing consumed
        v = int(spec[start:p])
        if v > (1 << 63) - 1:
            raise ValueError("Too many decimal digits in format string")
        return v, p

    v, pos = get_int(pos)
    if v != -2:
        width = v

    if pos < n and spec[pos] == ',':
        thousands = ','
        pos += 1
    if pos < n and spec[pos] == '_':
        if thousands:
            raise ValueError("Cannot specify both ',' and '_'.")
        thousands = '_'
        pos += 1
    if pos < n and spec[pos] == ',':
        if thousands == '_':
            raise ValueError("Cannot specify both ',' and '_'.")

    if pos < n and spec[pos] == '.':
        pos += 1
        v, pos = get_int(pos)
        if v == -2:
            raise ValueError("Format specifier missing precision")
        precision = v

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    if n - pos == 1:
        typ = spec[pos]
        pos += 1

    group_size = 3
    if thousands:
        if typ in ('d',):
            pass
        elif typ in ('b', 'o', 'x', 'X') and thousands == '_':
            group_size = 4
        else:
            raise ValueError("Cannot specify grouping with this type")

    if typ not in ('b', 'c', 'd', 'o', 'x', 'X', 'n'):
        raise ValueError("Unknown format code")

    # integer-specific errors
    if precision != -1:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_0:
        raise ValueError("Negative zero coercion (z) not allowed in integer format specifier")

    value = int(value)
    w = width if width >= 0 else 0

    if typ == 'c':
        if sign != '':
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with integer format specifier 'c'")
        body = chr(value)
        pad = w - len(body)
        if pad <= 0:
            return body
        if align == '<':
            return body + fill * pad
        if align == '^':
            l = pad // 2
            return fill * l + body + fill * (pad - l)
        return fill * pad + body  # '>' or '='

    neg = value < 0
    a = -value if neg else value
    prefix = ''
    if typ == 'b':
        digits = bin(a)[2:]
        if alternate:
            prefix = '0b'
    elif typ == 'o':
        digits = oct(a)[2:]
        if alternate:
            prefix = '0o'
    elif typ == 'x':
        digits = hex(a)[2:]
        if alternate:
            prefix = '0x'
    elif typ == 'X':
        digits = hex(a)[2:].upper()
        if alternate:
            prefix = '0X'
    else:
        digits = str(a)

    if neg:
        sgn = '-'
    elif sign == '+':
        sgn = '+'
    elif sign == ' ':
        sgn = ' '
    else:
        sgn = ''

    non_digit = len(sgn) + len(prefix)
    if fill == '0' and align == '=':
        min_width = w - non_digit
    else:
        min_width = 0

    if thousands:
        remaining = len(digits)
        p = len(digits)
        pieces = []
        mw = min_width
        seplen = 1
        while True:
            l = group_size
            l = min(l, max(max(remaining, mw), 1))
            n_zeros = max(0, l - remaining)
            n_chars = max(0, min(remaining, l))
            pieces.append('0' * n_zeros + digits[p - n_chars:p])
            p -= n_chars
            remaining -= n_chars
            mw -= l
            if remaining <= 0 and mw <= 0:
                break
            mw -= seplen
        grouped = thousands.join(reversed(pieces))
    else:
        grouped = digits

    padding = w - (non_digit + len(grouped))
    lp = rp = sp = 0
    if padding > 0:
        if align == '<':
            rp = padding
        elif align == '^':
            lp = padding // 2
            rp = padding - lp
        elif align == '=':
            sp = padding
        else:
            lp = padding

    return fill * lp + sgn + prefix + fill * sp + grouped + fill * rp
