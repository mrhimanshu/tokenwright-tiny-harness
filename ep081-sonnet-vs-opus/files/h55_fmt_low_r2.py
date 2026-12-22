"""
fmt(value, spec) -- reproduce Python 3.11's format(int, spec) without
calling format(), str.format(), __format__, %-formatting or f-string specs.
"""


_ALIGN_CHARS = "<>=^"
_SIGN_CHARS = "+- "
_GROUP_CHARS = ",_"


def _is_digit(ch):
    return "0" <= ch <= "9"


def _group_digits(digits, sep, size, min_width):
    """Insert `sep` every `size` digits (counting from the right).

    If min_width > 0, leading '0' digits are added (and grouped) until the
    total length, separators included, reaches min_width.  This mirrors
    CPython's zero-padding-with-grouping behaviour, e.g. 1234 with width 10
    and ',' gives '00,001,234'.
    """
    n = len(digits)
    out = []  # built right-to-left
    total = 0
    i = 0
    while i < n or total < min_width:
        if i > 0 and i % size == 0:
            out.append(sep)
            total += 1
        out.append(digits[n - 1 - i] if i < n else "0")
        total += 1
        i += 1
    return "".join(reversed(out))


def _pad(body, fill, align, width):
    n = width - len(body)
    if n <= 0:
        return body
    if align == "<":
        return body + fill * n
    if align == ">":
        return fill * n + body
    # '^'
    left = n // 2
    return fill * left + body + fill * (n - left)


def fmt(value: int, spec: str) -> str:
    s = spec
    n = len(s)
    pos = 0

    fill = " "
    align = None
    fill_specified = False
    align_specified = False

    # [[fill]align]
    if n >= 2 and s[1] in _ALIGN_CHARS:
        fill = s[0]
        align = s[1]
        fill_specified = True
        align_specified = True
        pos = 2
    elif n >= 1 and s[0] in _ALIGN_CHARS:
        align = s[0]
        align_specified = True
        pos = 1

    # [sign]
    sign = ""
    if pos < n and s[pos] in _SIGN_CHARS:
        sign = s[pos]
        pos += 1

    # ["z"]
    no_neg_zero = False
    if pos < n and s[pos] == "z":
        no_neg_zero = True
        pos += 1

    # ["#"]
    alternate = False
    if pos < n and s[pos] == "#":
        alternate = True
        pos += 1

    # ["0"]  -- int default alignment is '>', which becomes '=' with '0'
    if not fill_specified and pos < n and s[pos] == "0":
        fill = "0"
        if not align_specified:
            align = "="
        pos += 1

    if align is None:
        align = ">"

    # [width]
    width = 0
    start = pos
    while pos < n and _is_digit(s[pos]):
        pos += 1
    if pos > start:
        width = int(s[start:pos])

    # [grouping]
    grouping = None
    if pos < n and s[pos] in _GROUP_CHARS:
        grouping = s[pos]
        pos += 1
        if pos < n and s[pos] in _GROUP_CHARS:
            raise ValueError("Cannot specify both ',' and '_'.")

    # ["." precision]
    precision = None
    if pos < n and s[pos] == ".":
        pos += 1
        start = pos
        while pos < n and _is_digit(s[pos]):
            pos += 1
        if pos == start:
            raise ValueError("Format specifier missing precision")
        precision = int(s[start:pos])

    # [type]
    remaining = n - pos
    if remaining > 1:
        raise ValueError("Invalid format specifier")
    type_ = s[pos] if remaining == 1 else "d"

    # Errors that apply to every int format.
    if precision is not None:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_zero:
        raise ValueError(
            "Negative zero coercion (z) not allowed in integer format specifier"
        )
    if type_ not in "bcdoxX":
        raise ValueError(
            "Unknown format code '%s' for object of type 'int'" % type_
        )

    # ---- character type ----
    if type_ == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError(
                "Alternate form (#) not allowed with integer format specifier 'c'"
            )
        if grouping is not None:
            raise ValueError("Cannot specify '%s' with 'c'." % grouping)
        if align == "=":
            raise ValueError("'=' alignment not allowed in string format specifier")
        return _pad(chr(value), fill, align, width)

    # ---- integer types: d, b, o, x, X ----
    if grouping is not None and type_ != "d" and grouping == ",":
        raise ValueError("Cannot specify ',' with '%s'." % type_)

    neg = value < 0
    a = -value if neg else value

    if type_ == "d":
        digits = str(a)
        prefix = ""
        group_size = 3
    elif type_ == "b":
        digits = bin(a)[2:]
        prefix = "0b" if alternate else ""
        group_size = 4
    elif type_ == "o":
        digits = oct(a)[2:]
        prefix = "0o" if alternate else ""
        group_size = 4
    elif type_ == "x":
        digits = hex(a)[2:]
        prefix = "0x" if alternate else ""
        group_size = 4
    else:  # 'X'
        digits = hex(a)[2:].upper()
        prefix = "0X" if alternate else ""
        group_size = 4

    if grouping is not None:
        sep = grouping if type_ == "d" else "_"
    else:
        sep = ""

    if neg:
        sign_char = "-"
    elif sign == "+":
        sign_char = "+"
    elif sign == " ":
        sign_char = " "
    else:
        sign_char = ""

    lead = sign_char + prefix

    if align == "=" and fill == "0":
        # Zero padding goes between the prefix and the digits, and the
        # grouped zeros are counted toward the width.
        min_width = max(width - len(lead), 0)
        if grouping is not None:
            body_digits = _group_digits(digits, sep, group_size, min_width)
        else:
            body_digits = digits.rjust(min_width, "0")
        return lead + body_digits

    grouped = (
        _group_digits(digits, sep, group_size, 0) if grouping is not None else digits
    )

    if align == "=":
        pad_n = width - len(lead) - len(grouped)
        if pad_n > 0:
            return lead + fill * pad_n + grouped
        return lead + grouped

    return _pad(lead + grouped, fill, align, width)
