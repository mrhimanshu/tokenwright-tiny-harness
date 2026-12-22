import sys
import unicodedata


def _get_integer(spec, pos):
    """Parse decimal digits at pos; return (value or -1 if absent, new pos)."""
    start = pos
    acc = 0
    while pos < len(spec):
        digit = unicodedata.decimal(spec[pos], None)
        if digit is None:
            break
        acc = acc * 10 + int(digit)
        if acc > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    if pos == start:
        return -1, pos
    return acc, pos


def _group(digits, sep, size, min_width):
    """Insert separators, zero-extending to at least min_width characters."""
    parts = []
    remaining = len(digits)
    while True:
        n = min(size, max(remaining, min_width, 1))
        n_chars = min(remaining, n)
        parts.append("0" * (n - n_chars) + digits[remaining - n_chars:remaining])
        remaining -= n_chars
        min_width -= n
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1  # room for the separator
    return sep.join(reversed(parts))


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    end = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_specified = False
    align_specified = False

    if end >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        align = spec[1]
        fill_specified = align_specified = True
        pos = 2
    elif spec[0] in "<>=^":
        align = spec[0]
        align_specified = True
        pos = 1

    sign_opt = ""
    if pos < end and spec[pos] in "+- ":
        sign_opt = spec[pos]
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

    width, pos = _get_integer(spec, pos)

    sep = ""
    if pos < end and spec[pos] == ",":
        sep = ","
        pos += 1
    if pos < end and spec[pos] == "_":
        if sep:
            raise ValueError("Cannot specify both ',' and '_'.")
        sep = "_"
        pos += 1
    if pos < end and spec[pos] == "," and sep == "_":
        raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < end and spec[pos] == ".":
        precision, pos = _get_integer(spec, pos + 1)
        if precision == -1:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = spec[pos] if pos < end else "d"

    if typ not in ("b", "c", "d", "o", "x", "X"):
        raise ValueError("Unknown format code for object of type 'int'")

    group_size = 3
    if sep:
        if typ in ("b", "o", "x", "X") and sep == "_":
            group_size = 4
        elif typ != "d":
            raise ValueError("Cannot specify '" + sep + "' with '" + typ + "'.")

    if precision != -1:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_zero:
        raise ValueError(
            "Negative zero coercion (z) not allowed in format specifier "
            "for integer"
        )

    value = int(value)
    sign = ""
    prefix = ""

    if typ == "c":
        if sign_opt:
            raise ValueError(
                "Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError(
                "Alternate form (#) not allowed with integer format "
                "specifier 'c'")
        body = chr(value)
    else:
        if value < 0:
            sign = "-"
        elif sign_opt in ("+", " "):
            sign = sign_opt

        magnitude = abs(value)
        if typ == "d":
            body = str(magnitude)
        else:
            if typ == "b":
                text = bin(magnitude)
            elif typ == "o":
                text = oct(magnitude)
            else:
                text = hex(magnitude)
                if typ == "X":
                    text = text.upper()
            body = text[2:]
            if alternate:
                prefix = text[:2]

        if sep:
            min_width = 0
            if fill == "0" and align == "=":
                min_width = width - len(sign) - len(prefix)
            body = _group(body, sep, group_size, min_width)

    head = sign + prefix
    pad = max(0, width - len(head) - len(body))
    if align == "<":
        return head + body + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + head + body + fill * (pad - left)
    if align == "=":
        return head + fill * pad + body
    return fill * pad + head + body
