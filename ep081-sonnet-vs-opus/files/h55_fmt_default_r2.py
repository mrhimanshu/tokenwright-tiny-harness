"""
fmt(value, spec) -> str

Reproduces Python 3.11's built-in format(value, spec) for int values,
without calling format(), str.format(), __format__, %-formatting, or
f-string format specs.
"""

_ALIGN_CHARS = "<>=^"
_SIGN_CHARS = "+- "
_VALID_TYPES = ("b", "c", "d", "n", "o", "x", "X")


def _parse_spec(spec):
    """Parse a format spec per the int format-spec mini-language (CPython 3.11 rules)."""
    n = len(spec)
    pos = 0
    fill = " "
    fill_given = False
    align = None

    # [[fill]align]
    if n >= 2 and spec[1] in _ALIGN_CHARS:
        fill = spec[0]
        align = spec[1]
        fill_given = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGN_CHARS:
        align = spec[0]
        pos = 1

    # [sign]
    sign = ""
    if pos < n and spec[pos] in _SIGN_CHARS:
        sign = spec[pos]
        pos += 1

    # ["z"]
    no_neg_0 = False
    if pos < n and spec[pos] == "z":
        no_neg_0 = True
        pos += 1

    # ["#"]
    alt = False
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1

    # ["0"]: zero-padding flag
    if not fill_given and pos < n and spec[pos] == "0":
        fill = "0"
        if align is None:
            align = "="
        pos += 1

    # [width]
    width = None
    start = pos
    while pos < n and spec[pos].isdecimal():
        pos += 1
    if pos > start:
        width = int(spec[start:pos])

    # [grouping]
    thousands = None
    if pos < n and spec[pos] == ",":
        thousands = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if thousands is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        thousands = "_"
        pos += 1

    # ["." precision]  -- precision is never allowed for ints
    if pos < n and spec[pos] == ".":
        raise ValueError("Precision not allowed in integer format specifier")

    # [type]
    rest = spec[pos:]
    if len(rest) > 1:
        raise ValueError("Invalid format specifier")
    typ = rest if rest else "d"
    if typ not in _VALID_TYPES:
        raise ValueError("Unknown format code '%s' for object of type 'int'" % typ)

    return fill, align, sign, no_neg_0, alt, width, thousands, typ


def _group(digits, min_width, group, sep):
    """
    Insert thousands separators into `digits`, zero-padding so that the
    result is at least `min_width` characters long (separators included).
    Mirrors CPython's _PyUnicode_InsertThousandsGrouping.
    """
    remaining = len(digits)
    min_w = min_width
    groups = []
    while True:
        l = min(max(remaining, min_w, 1), group)
        n_chars = max(0, min(remaining, l))
        n_zeros = l - n_chars
        chunk = digits[remaining - n_chars:remaining] if n_chars > 0 else ""
        groups.append("0" * n_zeros + chunk)
        remaining -= n_chars
        min_w -= l
        if remaining <= 0 and min_w <= 0:
            break
        min_w -= len(sep)
    return sep.join(reversed(groups))


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    fill, align, sign, no_neg_0, alt, width, thousands, typ = _parse_spec(spec)

    if no_neg_0:
        raise ValueError("Negative zero coercion (z) not allowed in integer format specifier")

    # Grouping validity by presentation type.
    group = 0
    if thousands is not None:
        if typ == "d":
            group = 3
        elif typ in ("b", "o", "x", "X") and thousands == "_":
            group = 4
        else:
            if typ == "c":
                raise ValueError("Cannot specify '%s' with 'c'." % thousands)
            raise ValueError("Cannot specify '%s' with '%s'." % (thousands, typ))

    if typ == "n":
        typ = "d"

    if typ == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alt:
            raise ValueError("Alternate form (#) not allowed with integer format specifier 'c'")
        if align == "=":
            raise ValueError("'=' alignment not allowed in string format specifier")
        body = chr(value)
        pad_align = align if align is not None else ">"
        return _pad_plain(body, fill, pad_align, width)

    neg = value < 0
    a = -value if neg else value

    if typ == "b":
        digits = bin(a)[2:]
        prefix = "0b" if alt else ""
    elif typ == "o":
        digits = oct(a)[2:]
        prefix = "0o" if alt else ""
    elif typ == "x":
        digits = hex(a)[2:]
        prefix = "0x" if alt else ""
    elif typ == "X":
        digits = hex(a)[2:].upper()
        prefix = "0X" if alt else ""
    else:
        digits = str(a)
        prefix = ""

    if neg:
        sgn = "-"
    elif sign == "+":
        sgn = "+"
    elif sign == " ":
        sgn = " "
    else:
        sgn = ""

    head = sgn + prefix
    pad_align = align if align is not None else ">"

    # Zero padding with '=' alignment: pad the digit area to (width - sign - prefix),
    # with grouping separators counted toward that width.
    min_w = 0
    zero_eq = pad_align == "=" and fill == "0"
    if zero_eq and width is not None:
        min_w = width - len(head)

    if group:
        grouped = _group(digits, min_w, group, thousands)
    else:
        grouped = digits.rjust(min_w, "0") if min_w > 0 else digits

    body_len = len(head) + len(grouped)
    pad = 0 if width is None else width - body_len
    if pad <= 0:
        return head + grouped

    if pad_align == "<":
        return head + grouped + fill * pad
    if pad_align == ">":
        return fill * pad + head + grouped
    if pad_align == "^":
        left = pad // 2
        return fill * left + head + grouped + fill * (pad - left)
    # pad_align == "=": padding goes between sign/prefix and digits
    return head + fill * pad + grouped


def _pad_plain(body, fill, align, width):
    if width is None or len(body) >= width:
        return body
    pad = width - len(body)
    if align == "<":
        return body + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + body + fill * (pad - left)
    return fill * pad + body
