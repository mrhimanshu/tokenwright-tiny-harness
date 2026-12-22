import unicodedata


def _group(digits, g, sep, min_width):
    # Mirrors CPython's _PyUnicode_InsertThousandsGrouping with a constant group size.
    remaining = len(digits)
    pos = len(digits)
    parts = []
    while True:
        l = min(g, max(remaining, min_width, 1))
        n_chars = max(0, min(remaining, l))
        n_zeros = max(0, l - remaining)
        chunk = digits[pos - n_chars:pos] if n_chars else ""
        parts.append("0" * n_zeros + chunk)
        pos -= n_chars
        remaining -= n_chars
        min_width -= l
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(parts))


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_specified = False
    align_specified = False
    aligns = "<>=^"

    if n - pos >= 2 and spec[pos + 1] in aligns:
        align = spec[pos + 1]
        fill = spec[pos]
        fill_specified = True
        align_specified = True
        pos += 2
    elif n - pos >= 1 and spec[pos] in aligns:
        align = spec[pos]
        align_specified = True
        pos += 1

    sign = ""
    if n - pos >= 1 and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1

    no_neg_0 = False
    if n - pos >= 1 and spec[pos] == "z":
        no_neg_0 = True
        pos += 1

    alternate = False
    if n - pos >= 1 and spec[pos] == "#":
        alternate = True
        pos += 1

    if not fill_specified and n - pos >= 1 and spec[pos] == "0":
        fill = "0"
        if not align_specified:
            align = "="
        pos += 1

    def get_integer(p):
        start = p
        acc = 0
        while p < n and spec[p].isdecimal():
            try:
                d = int(spec[p])
            except ValueError:
                d = unicodedata.decimal(spec[p])
            acc = acc * 10 + d
            if acc > 2**63 - 1:
                raise ValueError("Too many decimal digits in format string")
            p += 1
        if p == start:
            return -1, p
        return acc, p

    width, pos = get_integer(pos)

    sep_kind = None  # None, ',' or '_'
    if pos < n and spec[pos] == ",":
        sep_kind = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if sep_kind is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep_kind = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        if sep_kind == "_":
            raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, pos = get_integer(pos)
        if precision == -1:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = ""
    if n - pos == 1:
        typ = spec[pos]
        pos += 1

    group_size = 3
    if sep_kind is not None:
        if typ in ("d", ""):
            pass
        elif typ in ("b", "o", "x", "X") and sep_kind == "_":
            group_size = 4
        else:
            raise ValueError("Cannot specify grouping with this format code")

    if typ not in ("", "b", "c", "d", "o", "x", "X"):
        raise ValueError("Unknown format code")

    if precision != -1:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_0:
        raise ValueError("Negative zero coercion (z) not allowed in integer format specifier")

    prefix = ""
    sign_str = ""
    if typ == "c":
        if sign != "":
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with integer format specifier 'c'")
        if value < 0 or value > 0x10FFFF:
            raise OverflowError("%c arg not in range(0x110000)")
        digits = chr(value)
    else:
        a = abs(value)
        if typ in ("", "d"):
            digits = str(a)
        elif typ == "b":
            digits = bin(a)[2:]
            if alternate:
                prefix = "0b"
        elif typ == "o":
            digits = oct(a)[2:]
            if alternate:
                prefix = "0o"
        elif typ == "x":
            digits = hex(a)[2:]
            if alternate:
                prefix = "0x"
        else:  # "X"
            digits = hex(a)[2:].upper()
            if alternate:
                prefix = "0X"
        if value < 0:
            sign_str = "-"
        elif sign == "+":
            sign_str = "+"
        elif sign == " ":
            sign_str = " "

    if width < 0:
        width = 0
    non_digit = len(sign_str) + len(prefix)

    if sep_kind is not None:
        if fill == "0" and align == "=":
            min_width = width - non_digit
        else:
            min_width = 0
        digits = _group(digits, group_size, sep_kind, min_width)

    total = non_digit + len(digits)
    lpad = rpad = spad = 0
    if total < width:
        padding = width - total
        if align == "<":
            rpad = padding
        elif align == ">":
            lpad = padding
        elif align == "^":
            lpad = padding // 2
            rpad = padding - lpad
        else:  # "="
            spad = padding

    return fill * lpad + sign_str + prefix + fill * spad + digits + fill * rpad
