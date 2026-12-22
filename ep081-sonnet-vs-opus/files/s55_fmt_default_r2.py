import unicodedata


def _group(d, size, sep, min_width):
    # Mirrors CPython's _PyUnicode_InsertThousandsGrouping (including
    # its zero-padding behaviour when min_width is given).
    remaining = len(d)
    parts = []
    while True:
        l = min(size, max(remaining, min_width, 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        parts.append("0" * n_zeros + d[remaining - n_chars:remaining])
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(parts))


def _digits(spec, pos, n):
    start = pos
    val = 0
    while pos < n:
        dv = unicodedata.decimal(spec[pos], None)
        if dv is None:
            break
        val = val * 10 + dv
        pos += 1
    if pos == start:
        return None, pos
    return val, pos


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    n = len(spec)
    pos = 0
    fill = " "
    align = None
    fill_spec = False

    if n >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        align = spec[1]
        fill_spec = True
        pos = 2
    elif n >= 1 and spec[0] in "<>=^":
        align = spec[0]
        pos = 1
    align_spec = align is not None

    sign = None
    if pos < n and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1

    no_neg_0 = False
    if pos < n and spec[pos] == "z":
        no_neg_0 = True
        pos += 1

    alternate = False
    if pos < n and spec[pos] == "#":
        alternate = True
        pos += 1

    if not fill_spec and pos < n and spec[pos] == "0":
        fill = "0"
        if not align_spec:
            align = "="
        pos += 1

    if align is None:
        align = ">"

    width, pos = _digits(spec, pos, n)
    if width is None:
        width = 0

    thousands = None  # None, ',', '_'
    if pos < n and spec[pos] == ",":
        thousands = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if thousands is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        thousands = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        if thousands == "_":
            raise ValueError("Cannot specify both ',' and '_'.")

    precision = None
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, pos = _digits(spec, pos, n)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    typ = "d"
    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    if n - pos == 1:
        typ = spec[pos]
        pos += 1

    group_size = 3
    if thousands is not None:
        if typ == "d":
            pass
        elif typ in "box" or typ == "X":
            if thousands == "_":
                group_size = 4
            else:
                raise ValueError("Cannot specify ',' with '%s'." % typ)
        else:
            raise ValueError("Cannot specify '%s' with '%s'." % (thousands, typ))

    if typ not in ("b", "c", "d", "o", "x", "X", "n"):
        raise ValueError("Unknown format code '%s' for object of type 'int'" % typ)
    if precision is not None:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_0:
        raise ValueError("Negative zero coercion (z) not allowed in integer format specifier")

    if typ == "c":
        if sign is not None:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with integer format specifier 'c'")
        body = chr(value)
        padding = width - len(body)
        if padding <= 0:
            return body
        if align == "<":
            return body + fill * padding
        if align == "^":
            left = padding // 2
            return fill * left + body + fill * (padding - left)
        return fill * padding + body  # '>' or '='

    neg = value < 0
    a = -value if neg else value
    prefix = ""
    if typ == "b":
        digits = bin(a)[2:]
        prefix = "0b"
    elif typ == "o":
        digits = oct(a)[2:]
        prefix = "0o"
    elif typ == "x":
        digits = hex(a)[2:]
        prefix = "0x"
    elif typ == "X":
        digits = hex(a)[2:].upper()
        prefix = "0X"
    else:
        digits = str(a)
    if not alternate:
        prefix = ""

    if neg:
        sgn = "-"
    elif sign == "+":
        sgn = "+"
    elif sign == " ":
        sgn = " "
    else:
        sgn = ""

    if fill == "0" and align == "=":
        min_width = width - len(sgn) - len(prefix)
    else:
        min_width = 0

    if thousands is not None:
        grouped = _group(digits, group_size, thousands, min_width)
    else:
        grouped = _group(digits, 10 ** 9, "", min_width) if min_width > len(digits) else digits

    padding = width - (len(sgn) + len(prefix) + len(grouped))
    lpad = rpad = spad = 0
    if padding > 0:
        if align == "<":
            rpad = padding
        elif align == ">":
            lpad = padding
        elif align == "^":
            lpad = padding // 2
            rpad = padding - lpad
        else:
            spad = padding

    return fill * lpad + sgn + prefix + fill * spad + grouped + fill * rpad
