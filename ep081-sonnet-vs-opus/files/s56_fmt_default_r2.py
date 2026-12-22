import sys

_ALIGNS = ("<", ">", "=", "^")


def _read_int(spec: str, pos: int):
    """Read a run of Unicode decimal digits. Return (number or None, new position)."""
    number = None
    while pos < len(spec) and spec[pos].isdecimal():
        number = (number or 0) * 10 + int(spec[pos])
        if number > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return number, pos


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

    sign = ""
    if pos < end and spec[pos] in ("+", "-", " "):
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

    if not fill_given and pos < end and spec[pos] == "0":
        fill = "0"
        if not align_given:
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
    kind = spec[pos] if pos < end else "d"

    if grouping:
        allowed = kind == "d" or (grouping == "_" and kind in ("b", "o", "x", "X"))
        if not allowed:
            raise ValueError(f"Cannot specify '{grouping}' with '{kind}'.")

    return fill, align, sign, z, alternate, width, grouping, precision, kind


def _group_digits(digits: str, min_width: int, size: int, sep: str) -> str:
    """Insert separators, zero-padding the digits to at least min_width."""
    groups = []  # built from right to left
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


def _pad(sign_prefix: str, body: str, fill: str, align: str, width: int) -> str:
    padding = max(0, width - len(sign_prefix) - len(body))
    if align == "<":
        return sign_prefix + body + fill * padding
    if align == "^":
        left = padding // 2
        return fill * left + sign_prefix + body + fill * (padding - left)
    if align == "=":
        return sign_prefix + fill * padding + body
    return fill * padding + sign_prefix + body


def fmt(value: int, spec: str) -> str:
    if not spec:
        return str(value)

    fill, align, sign, z, alternate, width, grouping, precision, kind = _parse(spec)
    width = width or 0

    if kind not in ("b", "c", "d", "o", "x", "X", "n"):
        raise ValueError(f"Unknown format code {kind!r} for object of type 'int'")
    if precision is not None:
        raise ValueError("Precision not allowed in integer format specifier")
    if z:
        raise ValueError("Negative zero coercion (z) not allowed in integer format specifier")

    if kind == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with integer format specifier 'c'")
        return _pad("", chr(value), fill, align, width)

    number = int(value)
    magnitude = abs(number)
    prefix = ""
    if kind in ("d", "n"):
        digits = str(magnitude)
    else:
        convert = {"b": bin, "o": oct, "x": hex, "X": hex}[kind]
        digits = convert(magnitude)[2:]
        if alternate:
            prefix = "0" + kind
        if kind == "X":
            digits = digits.upper()

    if number < 0:
        sign_char = "-"
    elif sign in ("+", " "):
        sign_char = sign
    else:
        sign_char = ""
    head = sign_char + prefix

    min_width = width - len(head) if fill == "0" and align == "=" else 0
    if grouping:
        size = 3 if kind == "d" else 4
        body = _group_digits(digits, min_width, size, grouping)
    else:
        body = "0" * max(0, min_width - len(digits)) + digits

    return _pad(head, body, fill, align, width)
