"""
fmt(value, spec) reproduces Python 3.11's format(int, spec) without calling
format(), str.format(), __format__, %-formatting, or f-string format specs.
"""

_ALIGN = "<>=^"
_DIGITS = "0123456789"


def _group(digits, sep, size, min_width):
    """Insert separators into `digits` every `size` characters from the right.

    Mirrors CPython's _PyUnicode_InsertThousandsGrouping, including the
    zero-padding behaviour used when min_width is requested: zeros are
    added on the left and separators are counted toward min_width.
    """
    parts = []
    pos = len(digits)
    remaining = len(digits)
    while True:
        length = min(size, max(remaining, min_width, 1))
        n_chars = max(0, min(remaining, length))
        n_zeros = max(0, length - remaining)
        parts.append("0" * n_zeros + digits[pos - n_chars:pos])
        pos -= n_chars
        remaining -= n_chars
        min_width -= length
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(parts))


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    s = spec
    n = len(s)
    pos = 0

    # [[fill]align]
    fill = " "
    fill_given = False
    align = None
    if n >= 2 and s[1] in _ALIGN:
        fill = s[0]
        align = s[1]
        fill_given = True
        pos = 2
    elif n >= 1 and s[0] in _ALIGN:
        align = s[0]
        pos = 1

    # [sign]
    sign = ""
    if pos < n and s[pos] in "+- ":
        sign = s[pos]
        pos += 1

    # ["z"] is not allowed for integers; it falls through to the type check
    # below and is rejected there, as Python does.

    # ["#"]
    alt = False
    if pos < n and s[pos] == "#":
        alt = True
        pos += 1

    # ["0"]
    if pos < n and s[pos] == "0" and not fill_given:
        fill = "0"
        if align is None:
            align = "="
        pos += 1

    # [width]
    width = None
    start = pos
    while pos < n and s[pos] in _DIGITS:
        pos += 1
    if pos > start:
        width = int(s[start:pos])

    # [grouping]
    grp = ""
    if pos < n and s[pos] in ",_":
        grp = s[pos]
        pos += 1

    # ["." precision] -- never allowed for integers
    if pos < n and s[pos] == ".":
        raise ValueError("Precision not allowed in integer format specifier")

    # [type]
    rest = s[pos:]
    if len(rest) > 1:
        raise ValueError("Invalid format specifier")
    t = rest if rest else None
    if t not in (None, "b", "c", "d", "n", "o", "x", "X"):
        raise ValueError("Unknown format code for object of type 'int'")

    # Grouping validation (per PEP 378 / PEP 515)
    group_size = 0
    if grp:
        if t in ("b", "o", "x", "X"):
            if grp == ",":
                raise ValueError("Cannot specify ',' with '%s'." % t)
            group_size = 4
        elif t in (None, "d"):
            group_size = 3
        else:
            raise ValueError("Cannot specify '%s' with '%s'." % (grp, t or "d"))

    if t == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alt:
            raise ValueError("Alternate form (#) not allowed with integer format specifier 'c'")
        if value < 0 or value > 0x10FFFF:
            raise OverflowError("%c arg not in range(0x110000)")
        digits = chr(value)
        lead = ""
        if fill == "0" and align == "=":
            # zero padding for 'c' is equivalent to generic '=' padding
            pass
    else:
        mag = abs(value)
        prefix = ""
        if t in (None, "d", "n"):
            digits = str(mag)
        elif t == "b":
            digits = bin(mag)[2:]
            prefix = "0b" if alt else ""
        elif t == "o":
            digits = oct(mag)[2:]
            prefix = "0o" if alt else ""
        elif t == "x":
            digits = hex(mag)[2:]
            prefix = "0x" if alt else ""
        else:  # "X"
            digits = hex(mag)[2:].upper()
            prefix = "0X" if alt else ""

        if value < 0:
            sign_str = "-"
        elif sign == "+":
            sign_str = "+"
        elif sign == " ":
            sign_str = " "
        else:
            sign_str = ""
        lead = sign_str + prefix

    zero_mode = (fill == "0" and align == "=")

    if t != "c":
        if group_size:
            min_w = (width - len(lead)) if (zero_mode and width is not None) else 0
            digits = _group(digits, grp, group_size, min_w)
        elif zero_mode and width is not None:
            need = width - len(lead) - len(digits)
            if need > 0:
                digits = "0" * need + digits

    body_len = len(lead) + len(digits)
    pad = (width - body_len) if width is not None else 0
    if align is None:
        align = ">"

    if pad <= 0:
        return lead + digits

    if align == "<":
        return lead + digits + fill * pad
    if align == ">":
        return fill * pad + lead + digits
    if align == "=":
        return lead + fill * pad + digits
    # "^"
    left = pad // 2
    right = pad - left
    return fill * left + lead + digits + fill * right
