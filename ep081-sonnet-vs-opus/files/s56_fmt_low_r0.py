import sys

_ALIGNS = ("<", ">", "=", "^")


def _parse_number(spec: str, pos: int):
    """Read a run of decimal digits (any Unicode decimal, as CPython does)."""
    start = pos
    result = 0
    while pos < len(spec) and spec[pos].isdecimal():
        digit = int(spec[pos])
        if result > (sys.maxsize - digit) // 10:
            raise ValueError("Too many decimal digits in format string")
        result = result * 10 + digit
        pos += 1
    return (result if pos > start else -1), pos


def _group(digits: str, min_width: int, size: int, sep: str) -> str:
    """Insert separators, zero-padding on the left up to min_width."""
    groups = []
    remaining = len(digits)
    while True:
        length = min(size, max(remaining, min_width, 1))
        zeros = max(0, length - remaining)
        chars = max(0, min(remaining, length))
        groups.append("0" * zeros + digits[remaining - chars:remaining])
        remaining -= chars
        min_width -= length
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(groups))


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_specified = False
    align_specified = False
    sign = ""

    if n >= 2 and spec[1] in _ALIGNS:
        fill, align = spec[0], spec[1]
        fill_specified = align_specified = True
        pos = 2
    elif spec[0] in _ALIGNS:
        align = spec[0]
        align_specified = True
        pos = 1

    if pos < n and spec[pos] in ("+", "-", " "):
        sign = spec[pos]
        pos += 1

    z_flag = False
    if pos < n and spec[pos] == "z":
        z_flag = True
        pos += 1

    alternate = False
    if pos < n and spec[pos] == "#":
        alternate = True
        pos += 1

    if not fill_specified and pos < n and spec[pos] == "0":
        fill = "0"
        if not align_specified:
            align = "="
        pos += 1

    width, pos = _parse_number(spec, pos)

    sep = ""
    if pos < n and spec[pos] == ",":
        sep = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if pos < n and spec[pos] == "," and sep == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, pos = _parse_number(spec, pos)
        if precision == -1:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")
    kind = spec[pos] if pos < n else "d"

    if kind not in ("b", "c", "d", "o", "x", "X"):
        raise ValueError("Unknown format code for object of type 'int'")
    if sep:
        if kind == "c" or (sep == "," and kind != "d"):
            raise ValueError(f"Cannot specify '{sep}' with '{kind}'.")
    if precision != -1:
        raise ValueError("Precision not allowed in integer format specifier")
    if z_flag:
        raise ValueError("Negative zero coercion (z) not allowed")

    prefix = ""
    sign_char = ""
    if kind == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with 'c'")
        digits = chr(value)
    else:
        magnitude = abs(value)
        if kind == "d":
            digits = str(magnitude)
        elif kind == "b":
            digits = bin(magnitude)[2:]
        elif kind == "o":
            digits = oct(magnitude)[2:]
        else:
            digits = hex(magnitude)[2:]
            if kind == "X":
                digits = digits.upper()

        if alternate and kind != "d":
            prefix = "0" + kind

        if value < 0:
            sign_char = "-"
        elif sign in ("+", " "):
            sign_char = sign

    non_digits = len(sign_char) + len(prefix)

    if sep:
        min_width = width - non_digits if fill == "0" and align == "=" else 0
        size = 3 if kind == "d" else 4
        digits = _group(digits, min_width, size, sep)

    padding = max(0, width - non_digits - len(digits))
    head = sign_char + prefix

    if align == "<":
        return head + digits + fill * padding
    if align == ">":
        return fill * padding + head + digits
    if align == "=":
        return head + fill * padding + digits
    left = padding // 2
    return fill * left + head + digits + fill * (padding - left)
