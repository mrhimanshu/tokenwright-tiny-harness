"""Reimplementation of format(value, spec) for int values (Python 3.11)."""

import sys

_ALIGNS = ("<", ">", "=", "^")


def _read_number(spec: str, pos: int):
    """Read a run of decimal digits; return (number or None, new position)."""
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

    if end >= 2 and spec[1] in _ALIGNS:
        fill, align = spec[0], spec[1]
        fill_specified = align_specified = True
        pos = 2
    elif end >= 1 and spec[0] in _ALIGNS:
        align = spec[0]
        align_specified = True
        pos = 1

    sign = ""
    if pos < end and spec[pos] in ("+", "-", " "):
        sign = spec[pos]
        pos += 1

    no_neg_zero = False
    if pos < end and spec[pos] == "z":
        no_neg_zero = True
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

    width, pos = _read_number(spec, pos)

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
        precision, pos = _read_number(spec, pos)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    kind = spec[pos] if pos < end else ""

    if grouping:
        allowed = kind in ("", "d", "e", "f", "g", "E", "G", "%", "F")
        if grouping == "_" and kind in ("b", "o", "x", "X"):
            allowed = True
        if not allowed:
            raise ValueError(f"Cannot specify '{grouping}' with '{kind}'.")

    return (fill, align, sign, no_neg_zero, alternate, width,
            grouping, precision, kind)


def _group(digits: str, sep: str, size: int, min_width: int) -> str:
    """Insert separators, zero-padding to at least min_width characters."""
    parts = []
    remaining = len(digits)
    while True:
        length = min(size, max(remaining, min_width, 1))
        chars = max(0, min(remaining, length))
        zeros = length - chars
        parts.append("0" * zeros + digits[remaining - chars:remaining])
        remaining -= chars
        min_width -= length
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(parts))


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    (fill, align, sign, no_neg_zero, alternate, width,
     grouping, precision, kind) = _parse(spec)

    # Float presentation types are outside the scope of this function.
    if kind not in ("", "b", "c", "d", "o", "x", "X", "n"):
        raise ValueError(f"Unknown format code {kind!r} for object of type 'int'")
    if precision is not None:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_zero:
        raise ValueError("Negative zero coercion (z) not allowed")

    sign_text = ""
    prefix = ""
    if kind == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with 'c'")
        digits = chr(value)
    else:
        if kind == "b":
            digits = bin(abs(value))[2:]
        elif kind == "o":
            digits = oct(abs(value))[2:]
        elif kind in ("x", "X"):
            digits = hex(abs(value))[2:]
            if kind == "X":
                digits = digits.upper()
        else:
            digits = str(abs(value))

        if alternate and kind in ("b", "o", "x", "X"):
            prefix = "0" + kind

        if value < 0:
            sign_text = "-"
        elif sign in ("+", " "):
            sign_text = sign

    width = -1 if width is None else width
    min_width = 0
    if fill == "0" and align == "=":
        min_width = width - len(sign_text) - len(prefix)

    if grouping:
        size = 4 if kind in ("b", "o", "x", "X") else 3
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
