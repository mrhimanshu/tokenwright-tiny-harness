import sys

_ALIGNS = ("<", ">", "=", "^")


def _read_int(spec: str, pos: int):
    """Read a run of decimal digits; return (number or None, new position)."""
    start = pos
    number = 0
    while pos < len(spec) and spec[pos].isdecimal():
        number = number * 10 + int(spec[pos])
        if number > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (number if pos > start else None), pos


def fmt(value: int, spec: str) -> str:
    if not spec:
        return str(value)

    end = len(spec)
    pos = 0
    fill = " "
    align = None
    fill_specified = False

    if end >= 2 and spec[1] in _ALIGNS:
        fill, align = spec[0], spec[1]
        fill_specified = True
        pos = 2
    elif spec[0] in _ALIGNS:
        align = spec[0]
        pos = 1

    sign = None
    if pos < end and spec[pos] in ("+", "-", " "):
        sign = spec[pos]
        pos += 1

    z_flag = False
    if pos < end and spec[pos] == "z":
        z_flag = True
        pos += 1

    alternate = False
    if pos < end and spec[pos] == "#":
        alternate = True
        pos += 1

    if not fill_specified and pos < end and spec[pos] == "0":
        fill = "0"
        if align is None:
            align = "="
        pos += 1

    width, pos = _read_int(spec, pos)

    grouping = ""
    if pos < end and spec[pos] == ",":
        grouping = ","
        pos += 1
    if pos < end and spec[pos] == "_":
        if grouping:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = "_"
        pos += 1
    if pos < end and spec[pos] == "," and grouping == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    precision = None
    if pos < end and spec[pos] == ".":
        precision, pos = _read_int(spec, pos + 1)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    kind = spec[pos] if pos < end else ""

    if kind not in ("", "b", "c", "d", "o", "x", "X"):
        raise ValueError("Unknown format code for object of type 'int'")
    if grouping:
        if kind == "c" or (grouping == "," and kind not in ("", "d")):
            raise ValueError(f"Cannot specify '{grouping}' with '{kind}'.")
    if precision is not None:
        raise ValueError("Precision not allowed in integer format specifier")
    if z_flag:
        raise ValueError("Negative zero coercion (z) not allowed")

    sign_text = ""
    prefix = ""
    group_size = 3

    if kind == "c":
        if sign is not None:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with 'c'")
        digits = chr(value)
    else:
        magnitude = abs(value)
        if kind in ("", "d"):
            digits = str(magnitude)
        else:
            group_size = 4
            if kind == "b":
                digits = bin(magnitude)[2:]
            elif kind == "o":
                digits = oct(magnitude)[2:]
            else:
                digits = hex(magnitude)[2:]
                if kind == "X":
                    digits = digits.upper()
            if alternate:
                prefix = "0" + kind

        if value < 0:
            sign_text = "-"
        elif sign in ("+", " "):
            sign_text = sign

    if width is None:
        width = 0
    if align is None:
        align = ">"

    # Zero padding becomes part of the digits, so that it gets grouped too.
    min_width = 0
    if fill == "0" and align == "=":
        min_width = width - len(sign_text) - len(prefix)

    if grouping:
        # A grouped number of n digits has length n + (n - 1) // group_size.
        # Find the smallest n that reaches min_width.
        count = len(digits)
        if min_width > 0:
            needed = min_width - (min_width - 1) // (group_size + 1)
            count = max(count, needed)
        digits = digits.rjust(count, "0")
        head = count % group_size or group_size
        groups = [digits[:head]]
        groups.extend(
            digits[i:i + group_size] for i in range(head, count, group_size)
        )
        digits = grouping.join(groups)
    elif min_width > len(digits):
        digits = digits.rjust(min_width, "0")

    padding = max(0, width - len(sign_text) - len(prefix) - len(digits))
    body = sign_text + prefix + digits

    if align == "<":
        return body + fill * padding
    if align == ">":
        return fill * padding + body
    if align == "^":
        left = padding // 2
        return fill * left + body + fill * (padding - left)
    return sign_text + prefix + fill * padding + digits
