"""
fmt(value, spec) reproduces Python 3.11's format(int, spec) for the int
presentation types none, 'b', 'c', 'd', 'o', 'x', 'X' (plus 'n', which
behaves like 'd' without grouping). It never calls format(), str.format(),
__format__, %-formatting, or f-string format specs.
"""

_ALIGNS = "<>=^"
_SIGNS = "+- "
_DIGITS = "0123456789"


def _group(digits, size, sep, min_width):
    """
    Insert `sep` every `size` digits, counting separators toward `min_width`
    by zero-padding on the left. This mirrors CPython's
    _PyUnicode_InsertThousandsGrouping, including its handling of min_width.
    """
    remaining = len(digits)
    pos = len(digits)
    mw = min_width
    parts = []  # built right-to-left; reversed at the end
    while True:
        length = min(size, max(remaining, mw, 1))
        n_zeros = max(0, length - remaining)
        n_chars = max(0, min(remaining, length))
        parts.append("0" * n_zeros + digits[pos - n_chars:pos])
        pos -= n_chars
        remaining -= n_chars
        mw -= length
        if remaining <= 0 and mw <= 0:
            break
        mw -= 1
        parts.append(sep)
    return "".join(reversed(parts))


def fmt(value: int, spec: str) -> str:
    v = int(value)
    if not isinstance(spec, str):
        raise TypeError("format spec must be a str")
    if spec == "":
        return str(v)

    # ---- Parse the format specification (CPython 3.11 order) ----
    n = len(spec)
    pos = 0
    fill = " "
    align = None
    fill_given = False

    if n >= 2 and spec[1] in _ALIGNS:
        fill = spec[0]
        align = spec[1]
        fill_given = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGNS:
        align = spec[0]
        pos = 1

    sign = ""
    if pos < n and spec[pos] in _SIGNS:
        sign = spec[pos]
        pos += 1

    zflag = False
    if pos < n and spec[pos] == "z":
        zflag = True
        pos += 1

    alt = False
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1

    # '0' flag: only when no fill char was given explicitly.
    if not fill_given and pos < n and spec[pos] == "0":
        fill = "0"
        if align is None:
            align = "="
        pos += 1

    width = None
    start = pos
    while pos < n and spec[pos] in _DIGITS:
        pos += 1
    if pos > start:
        width = int(spec[start:pos])

    grouping = ""
    if pos < n and spec[pos] in ",_":
        grouping = spec[pos]
        pos += 1
        if pos < n and spec[pos] in ",_":
            raise ValueError("Cannot specify both ',' and '_'.")

    if pos < n and spec[pos] == ".":
        # Integers never accept a precision (missing or not).
        raise ValueError("Precision not allowed in integer format specifier")

    rest = spec[pos:]
    if len(rest) > 1:
        raise ValueError("Invalid format specifier")
    typ = rest if rest else "d"

    if zflag:
        raise ValueError(
            "Negative zero coercion (z) not allowed in integer format specifier")

    if typ not in ("b", "c", "d", "n", "o", "x", "X"):
        raise ValueError("Unknown format code '%s' for object of type 'int'" % typ)

    # ---- Validate combinations ----
    if typ == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alt:
            raise ValueError(
                "Alternate form (#) not allowed with integer format specifier 'c'")
        if grouping:
            raise ValueError("Cannot specify '%s' with 'c'." % grouping)
    elif grouping:
        if typ in ("b", "o", "x", "X"):
            if grouping == ",":
                raise ValueError("Cannot specify ',' with '%s'." % typ)
        elif typ == "n":
            raise ValueError("Cannot specify '%s' with 'n'." % grouping)
        # 'd' (explicit or default) accepts ',' and '_' with groups of 3.

    # ---- Produce the raw pieces ----
    neg = v < 0
    a = -v if neg else v
    prefix = ""

    if typ == "c":
        if v < 0 or v > 0x10FFFF:
            raise OverflowError("%c arg not in range(0x110000)")
        digits = chr(v)
        sgn = ""
    else:
        if typ in ("d", "n"):
            digits = str(a)
        elif typ == "b":
            digits = bin(a)[2:]
            prefix = "0b" if alt else ""
        elif typ == "o":
            digits = oct(a)[2:]
            prefix = "0o" if alt else ""
        elif typ == "x":
            digits = hex(a)[2:]
            prefix = "0x" if alt else ""
        else:  # "X"
            digits = hex(a)[2:].upper()
            prefix = "0X" if alt else ""

        if neg:
            sgn = "-"
        elif sign in ("", "-"):
            sgn = ""
        else:
            sgn = sign

    lead = sgn + prefix

    # ---- Zero padding and grouping ----
    zero_pad = (fill == "0" and align == "=")
    min_width = 0
    if zero_pad and width is not None:
        min_width = max(0, width - len(lead))

    if grouping:
        size = 4 if typ in ("b", "o", "x", "X") else 3
        body = _group(digits, size, grouping, min_width)
    else:
        body = digits.rjust(min_width, "0") if min_width else digits

    # ---- Alignment / padding ----
    total = len(lead) + len(body)
    pad = (width or 0) - total
    if pad <= 0:
        return lead + body

    al = align if align is not None else ">"
    if al == "<":
        return lead + body + fill * pad
    if al == ">":
        return fill * pad + lead + body
    if al == "^":
        left = pad // 2
        right = pad - left
        return fill * left + lead + body + fill * right
    # al == "="
    return lead + fill * pad + body
