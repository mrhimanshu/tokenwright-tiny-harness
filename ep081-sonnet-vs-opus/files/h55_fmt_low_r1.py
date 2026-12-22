"""Reimplementation of Python 3.11's int formatting (format(value, spec)) for
the int type codes: none, 'b', 'c', 'd', 'o', 'x', 'X'.

Only the standard library is used. No format(), str.format(), __format__,
%-formatting, or f-string format specs are used.
"""

_ALIGNS = "<>=^"
_SIGNS = "+- "


def _is_ascii_digit(ch):
    return "0" <= ch <= "9"


def _insert_separator(digits, sep, size):
    """Insert `sep` every `size` digits counting from the right."""
    parts = []
    while len(digits) > size:
        parts.append(digits[-size:])
        digits = digits[:-size]
    parts.append(digits)
    parts.reverse()
    return sep.join(parts)


def _grouped_min_width(digits, sep, size, min_width):
    """Group `digits` with `sep` and, if needed, add leading zero digits
    until the grouped string is at least `min_width` characters long
    (mirrors CPython's zero-padding with thousands separators)."""
    if sep is None:
        return digits.rjust(min_width, "0") if min_width > len(digits) else digits

    def length_for(n):
        # n digits grouped by `size` with separators between groups
        return n + (n - 1) // size if n > 0 else 0

    lo = len(digits)
    if length_for(lo) >= min_width:
        return _insert_separator(digits, sep, size)
    hi = max(lo, min_width)
    while lo < hi:
        mid = (lo + hi) // 2
        if length_for(mid) >= min_width:
            hi = mid
        else:
            lo = mid + 1
    return _insert_separator(digits.rjust(lo, "0"), sep, size)


def fmt(value, spec):
    if spec == "":
        return str(value)

    value = int(value)
    n = len(spec)
    pos = 0

    # [[fill]align]
    fill = " "
    fill_given = False
    align = None
    if n >= 2 and spec[1] in _ALIGNS:
        fill = spec[0]
        align = spec[1]
        fill_given = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGNS:
        align = spec[0]
        pos = 1

    # [sign]
    sign = None
    if pos < n and spec[pos] in _SIGNS:
        sign = spec[pos]
        pos += 1

    # ["z"]  (never valid for integers)
    z_flag = False
    if pos < n and spec[pos] == "z":
        z_flag = True
        pos += 1

    # ["#"]
    alt = False
    if pos < n and spec[pos] == "#":
        alt = True
        pos += 1

    # ["0"]
    if not fill_given and pos < n and spec[pos] == "0":
        fill = "0"
        if align is None:
            align = "="
        pos += 1

    # [width]
    width = -1
    start = pos
    while pos < n and _is_ascii_digit(spec[pos]):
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

    # ["." precision]  (never valid for integers)
    if pos < n and spec[pos] == ".":
        raise ValueError("Precision not allowed in integer format specifier")

    # [type]
    remaining = n - pos
    if remaining > 1:
        raise ValueError("Invalid format specifier")
    type_ = spec[pos] if remaining == 1 else "d"

    if z_flag:
        raise ValueError("Negative zero coercion (z) not allowed in integer format specifier")
    if type_ not in ("b", "c", "d", "o", "x", "X"):
        raise ValueError("Unknown format code '%s' for object of type 'int'" % type_)

    # Grouping rules
    group_size = None
    if grouping is not None:
        if type_ in ("b", "o", "x", "X"):
            if grouping == "_":
                group_size = 4
            else:
                raise ValueError("Cannot specify ',' with '%s'." % type_)
        elif type_ == "d":
            group_size = 3
        else:
            raise ValueError("Cannot specify '%s' with '%s'." % (grouping, type_))

    # Build the digit string and prefix
    if type_ == "c":
        if sign is not None:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alt:
            raise ValueError("Alternate form (#) not allowed with integer format specifier 'c'")
        if value < 0 or value > 0x10FFFF:
            raise ValueError("%c arg not in range(0x110000)")
        digits = chr(value)
        prefix = ""
        negative = False
    else:
        negative = value < 0
        a = -value if negative else value
        if type_ == "d":
            digits = str(a)
            prefix = ""
        elif type_ == "b":
            digits = bin(a)[2:]
            prefix = "0b" if alt else ""
        elif type_ == "o":
            digits = oct(a)[2:]
            prefix = "0o" if alt else ""
        elif type_ == "x":
            digits = hex(a)[2:]
            prefix = "0x" if alt else ""
        else:  # "X"
            digits = hex(a)[2:].upper()
            prefix = "0X" if alt else ""

    # Sign character
    if type_ == "c":
        sign_char = ""
    elif negative:
        sign_char = "-"
    elif sign == "+":
        sign_char = "+"
    elif sign == " ":
        sign_char = " "
    else:
        sign_char = ""

    body_pre = sign_char + prefix

    zero_pad = (fill == "0" and align == "=")

    if zero_pad and width >= 0:
        # Zero padding goes between sign/prefix and digits; grouping is
        # applied so that the total width (including separators) is met.
        min_width = width - len(body_pre)
        if group_size is not None:
            sep = grouping
            digits = _grouped_min_width(digits, sep, group_size, min_width)
        else:
            digits = _grouped_min_width(digits, None, 1, min_width)
        return body_pre + digits

    if group_size is not None:
        digits = _insert_separator(digits, grouping, group_size)

    if align is None:
        align = ">"

    content_len = len(body_pre) + len(digits)
    pad = max(0, width - content_len) if width >= 0 else 0

    if align == "<":
        return body_pre + digits + fill * pad
    if align == ">":
        return fill * pad + body_pre + digits
    if align == "^":
        left = pad // 2
        right = pad - left
        return fill * left + body_pre + digits + fill * right
    # align == "="
    return body_pre + fill * pad + digits
