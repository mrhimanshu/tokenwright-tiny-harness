"""Reimplementation of format(int, spec) for integer presentation types."""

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
    fill_given = align_given = False

    if end >= 2 and spec[1] in _ALIGNS:
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif end >= 1 and spec[0] in _ALIGNS:
        align = spec[0]
        align_given = True
        pos = 1

    def accept(chars):
        nonlocal pos
        if pos < end and spec[pos] in chars:
            pos += 1
            return spec[pos - 1]
        return ""

    sign = accept("+- ")
    no_neg_zero = accept("z")
    alternate = accept("#")

    if not fill_given and accept("0"):
        fill = "0"
        if not align_given:
            align = "="

    width, pos = _read_number(spec, pos)

    grouping = accept(",")
    if accept("_"):
        if grouping:
            raise ValueError("Cannot specify both ',' and '_'.")
        grouping = "_"
    if grouping == "_" and accept(","):
        raise ValueError("Cannot specify both ',' and '_'.")

    precision = None
    if accept("."):
        precision, pos = _read_number(spec, pos)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    kind = spec[pos:]

    return (fill, align, sign, no_neg_zero, alternate, width or 0,
            grouping, precision, kind)


def _group(digits: str, size: int, sep: str, min_width: int) -> str:
    """Insert separators, adding leading zeros until min_width is reached."""
    chunks = []
    remaining = len(digits)
    while True:
        length = min(size, max(remaining, min_width, 1))
        zeros = max(0, length - remaining)
        taken = length - zeros
        chunks.append("0" * zeros + digits[remaining - taken:remaining])
        remaining -= taken
        min_width -= length
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= len(sep)
    return sep.join(reversed(chunks))


def fmt(value: int, spec: str) -> str:
    if not spec:
        return str(value)

    (fill, align, sign, no_neg_zero, alternate, width,
     grouping, precision, kind) = _parse(spec)

    if kind not in ("", "b", "c", "d", "o", "x", "X"):
        raise ValueError("Unknown format code for object of type 'int'")
    if grouping == "," and kind not in ("", "d"):
        raise ValueError(f"Cannot specify ',' with {kind!r}.")
    if grouping == "_" and kind == "c":
        raise ValueError("Cannot specify '_' with 'c'.")
    if precision is not None:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_zero:
        raise ValueError("Negative zero coercion (z) not allowed")

    prefix = ""
    sign_text = ""
    if kind == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with 'c'")
        body = chr(value)
    else:
        if value < 0:
            sign_text = "-"
        elif sign in ("+", " "):
            sign_text = sign

        magnitude = abs(value)
        if kind in ("", "d"):
            body = str(magnitude)
        else:
            convert = {"b": bin, "o": oct, "x": hex, "X": hex}[kind]
            body = convert(magnitude)[2:]
            if kind == "X":
                body = body.upper()
            if alternate:
                prefix = "0" + kind

    head = sign_text + prefix

    # Zero padding becomes part of the digits, so that it is grouped too.
    min_digits = 0
    if fill == "0" and align == "=":
        min_digits = width - len(head)

    if kind != "c":
        if grouping:
            size = 3 if kind in ("", "d") else 4
            body = _group(body, size, grouping, min_digits)
        else:
            body = "0" * max(0, min_digits - len(body)) + body

    padding = max(0, width - len(head) - len(body))
    if align == "<":
        return head + body + fill * padding
    if align == "=":
        return head + fill * padding + body
    if align == "^":
        left = padding // 2
        return fill * left + head + body + fill * (padding - left)
    return fill * padding + head + body
