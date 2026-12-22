"""Pure-Python reimplementation of format(int, spec) as in Python 3.11.

Supported presentation types: none, b, c, d, o, x, X.
"""

import sys

_ALIGNS = ("<", ">", "=", "^")
_SIGNS = ("+", "-", " ")


def _read_int(spec: str, pos: int):
    """Read a run of decimal digits (any Unicode decimal, as CPython does)."""
    start = pos
    number = 0
    while pos < len(spec) and spec[pos].isdecimal():
        number = number * 10 + int(spec[pos])
        if number > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (number if pos > start else None), pos


def _parse(spec: str):
    pos = 0
    end = len(spec)
    fill = " "
    align = ">"
    fill_specified = False
    align_specified = False

    if end - pos >= 2 and spec[pos + 1] in _ALIGNS:
        fill, align = spec[pos], spec[pos + 1]
        fill_specified = align_specified = True
        pos += 2
    elif end - pos >= 1 and spec[pos] in _ALIGNS:
        align = spec[pos]
        align_specified = True
        pos += 1

    sign = ""
    if pos < end and spec[pos] in _SIGNS:
        sign = spec[pos]
        pos += 1

    z = False
    if pos < end and spec[pos] == "z":
        z = True
        pos += 1

    alternate = False
    if pos < end and spec[pos] == "#":
        alternate = True
        pos += 1

    if not fill_specified and pos < end and spec[pos] == "0":
        fill = "0"
        if not align_specified:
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
        pos += 1
        precision, pos = _read_int(spec, pos)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    type_ = spec[pos] if pos < end else "d"

    if grouping:
        allowed = ("d",) if grouping == "," else ("d", "b", "o", "x", "X")
        if type_ not in allowed:
            raise ValueError(f"Cannot specify '{grouping}' with {type_!r}.")

    return fill, align, sign, z, alternate, width, grouping, precision, type_


def _group(digits: str, sep: str, size: int, min_width: int) -> str:
    """Insert separators, zero-padding to at least min_width characters."""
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

    (fill, align, sign, z, alternate,
     width, grouping, precision, type_) = _parse(spec)

    if type_ not in ("b", "c", "d", "o", "x", "X"):
        raise ValueError(f"Unknown format code {type_!r} for object of type 'int'")
    if precision is not None:
        raise ValueError("Precision not allowed in integer format specifier")
    if z:
        raise ValueError("Negative zero coercion (z) not allowed in integer "
                         "format specifier")

    sign_text = ""
    prefix = ""
    if type_ == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with integer "
                             "format specifier 'c'")
        digits = chr(value)
    else:
        number = int(value)
        magnitude = abs(number)
        if type_ == "d":
            digits = str(magnitude)
        elif type_ == "b":
            digits = bin(magnitude)[2:]
        elif type_ == "o":
            digits = oct(magnitude)[2:]
        else:
            digits = hex(magnitude)[2:]
            if type_ == "X":
                digits = digits.upper()

        if alternate and type_ != "d":
            prefix = "0" + type_

        if number < 0:
            sign_text = "-"
        elif sign in ("+", " "):
            sign_text = sign

    width = -1 if width is None else width
    min_width = 0
    if fill == "0" and align == "=":
        min_width = width - len(sign_text) - len(prefix)

    if grouping:
        size = 3 if type_ == "d" else 4
        body = _group(digits, grouping, size, min_width)
    else:
        body = "0" * max(0, min_width - len(digits)) + digits

    padding = max(0, width - len(sign_text) - len(prefix) - len(body))
    head = sign_text + prefix

    if align == "<":
        return head + body + fill * padding
    if align == "=":
        return head + fill * padding + body
    if align == "^":
        left = padding // 2
        return fill * left + head + body + fill * (padding - left)
    return fill * padding + head + body
