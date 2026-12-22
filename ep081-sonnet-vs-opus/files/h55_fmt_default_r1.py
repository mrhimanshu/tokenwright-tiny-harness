"""
fmt(value, spec) reproduces Python 3.11's format(value, spec) for int values,
restricted to the presentation types none, 'b', 'c', 'd', 'o', 'x', 'X' (plus
'n', treated as 'd' without grouping). It does not call format(), str.format(),
__format__, %-formatting or f-string specs.
"""

_ALIGNS = "<>=^"
_SIGNS = "+- "
_DIGITS = "0123456789"


def _group_digits(digits, min_width, sep, size):
    """Insert separators into `digits`, mirroring CPython's
    _PyUnicode_InsertThousandsGrouping with a minimum total width.
    Zero padding is grouped too, and min_width counts separators."""
    groups = []
    remaining = len(digits)
    mw = min_width
    while True:
        length = min(size, max(remaining, mw, 1))
        n_zeros = max(0, length - remaining)
        n_chars = max(0, min(remaining, length))
        start = remaining - n_chars
        groups.append("0" * n_zeros + digits[start:remaining])
        remaining = start
        mw -= length
        if remaining <= 0 and mw <= 0:
            break
        mw -= len(sep)
    return sep.join(reversed(groups))


def fmt(value, spec):
    if spec == "":
        return str(value)

    n = len(spec)
    pos = 0

    # [[fill]align]
    fill = " "
    fill_given = False
    align = None
    if n >= 2 and spec[1] in _ALIGNS:
        fill, align, fill_given, pos = spec[0], spec[1], True, 2
    elif n >= 1 and spec[0] in _ALIGNS:
        align, pos = spec[0], 1

    # [sign]
    sign = None
    if pos < n and spec[pos] in _SIGNS:
        sign = spec[pos]
        pos += 1

    # ["z"]
    z = False
    if pos < n and spec[pos] == "z":
        z = True
        pos += 1

    # ["#"]
    alt = False
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1

    # ["0"]  (zero flag: only when no fill was given explicitly)
    if pos < n and spec[pos] == "0" and not fill_given:
        fill = "0"
        if align is None:
            align = "="
        pos += 1

    # [width]
    width = 0
    start = pos
    while pos < n and spec[pos] in _DIGITS:
        pos += 1
    if pos > start:
        width = int(spec[start:pos])

    # [grouping]
    grouping = None
    if pos < n and spec[pos] == ",":
        grouping = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if grouping is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = "_"
        pos += 1
    if pos < n and spec[pos] == "," and grouping == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    # ["." precision]  -- never allowed for integers
    if pos < n and spec[pos] == ".":
        raise ValueError("Precision not allowed in integer format specifier")

    # [type]
    rest = spec[pos:]
    if len(rest) > 1:
        raise ValueError("Invalid format specifier")
    ptype = rest if rest else "d"

    if z:
        raise ValueError(
            "Negative zero coercion (z) not allowed in integer format specifier")

    if ptype not in ("b", "c", "d", "n", "o", "x", "X"):
        raise ValueError("Unknown format code '%s' for object of type 'int'" % ptype)

    if grouping is not None:
        if ptype in ("b", "o", "x", "X"):
            if grouping == ",":
                raise ValueError(
                    "Cannot specify ',' with '%s'." % ptype)
        elif ptype != "d":
            raise ValueError(
                "Cannot specify '%s' with '%s'." % (grouping, ptype))

    if ptype == "c":
        if sign is not None:
            raise ValueError(
                "Sign not allowed with integer format specifier 'c'")
        if alt:
            raise ValueError(
                "Alternate form (#) not allowed with integer format specifier 'c'")
        if not (0 <= value <= 0x10FFFF):
            raise OverflowError("%c arg not in range(0x110000)")
        body_chars = chr(value)
        sign_str = ""
        prefix = ""
    else:
        mag = abs(value)
        if ptype == "b":
            digits, prefix = bin(mag)[2:], "0b"
        elif ptype == "o":
            digits, prefix = oct(mag)[2:], "0o"
        elif ptype == "x":
            digits, prefix = hex(mag)[2:], "0x"
        elif ptype == "X":
            digits, prefix = hex(mag)[2:].upper(), "0X"
        else:  # 'd' or 'n'
            digits, prefix = str(mag), ""
        if not alt:
            prefix = ""

        if value < 0:
            sign_str = "-"
        elif sign == "+":
            sign_str = "+"
        elif sign == " ":
            sign_str = " "
        else:
            sign_str = ""

        if grouping is not None:
            size = 4 if ptype in ("b", "o", "x", "X") else 3
            if fill == "0" and align == "=":
                min_w = width - len(sign_str) - len(prefix)
            else:
                min_w = 0
            body_chars = _group_digits(digits, min_w, grouping, size)
        else:
            body_chars = digits

    if align is None:
        align = ">"

    head = sign_str + prefix
    total = len(head) + len(body_chars)
    pad = width - total if width > total else 0

    if align == "<":
        return head + body_chars + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + head + body_chars + fill * (pad - left)
    if align == "=":
        return head + fill * pad + body_chars
    # '>'
    return fill * pad + head + body_chars
