"""Re-implementation of Python 3.11's format(int, spec) for int values."""

import sys
import unicodedata

_ALIGN = "<>=^"


def _get_integer(spec, pos):
    """Mimic CPython's get_integer: read Unicode decimal digits."""
    n = len(spec)
    start = pos
    acc = 0
    while pos < n:
        ch = spec[pos]
        if not ch.isdecimal():
            break
        d = unicodedata.decimal(ch, -1)
        if d < 0:
            break
        acc = acc * 10 + d
        if acc > sys.maxsize:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return acc, pos - start, pos


def _group(digits, min_width, sep, size):
    """Mimic _PyUnicode_InsertThousandsGrouping (including zero padding)."""
    remaining = len(digits)
    pos = len(digits)
    pieces = []
    if sep:
        while True:
            l = min(size, max(remaining, min_width, 1))
            n_zeros = max(0, l - remaining)
            n_chars = max(0, min(remaining, l))
            pieces.append("0" * n_zeros + digits[pos - n_chars:pos])
            pos -= n_chars
            remaining -= n_chars
            min_width -= l
            if remaining <= 0 and min_width <= 0:
                break
            min_width -= len(sep)
        return sep.join(reversed(pieces))
    else:
        l = max(remaining, min_width, 1)
        n_zeros = max(0, l - remaining)
        return "0" * n_zeros + digits


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    n = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_specified = False
    align_specified = False

    if n >= 2 and spec[1] in _ALIGN:
        fill = spec[0]
        align = spec[1]
        fill_specified = align_specified = True
        pos = 2
    elif n >= 1 and spec[0] in _ALIGN:
        align = spec[0]
        align_specified = True
        pos = 1

    sign = ""
    if pos < n and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1

    no_neg_0 = False
    if pos < n and spec[pos] == "z":
        no_neg_0 = True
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

    width, consumed, pos = _get_integer(spec, pos)
    if consumed == 0:
        width = -1

    thousands = None
    if pos < n and spec[pos] == ",":
        thousands = ","
        pos += 1
    if pos < n and spec[pos] == "_":
        if thousands is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        thousands = "_"
        pos += 1
    if pos < n and spec[pos] == ",":
        if thousands == "_":
            raise ValueError("Cannot specify both ',' and '_'.")

    precision = -1
    if pos < n and spec[pos] == ".":
        pos += 1
        precision, consumed, pos = _get_integer(spec, pos)
        if consumed == 0:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError("Invalid format specifier")

    typ = spec[pos] if n - pos == 1 else "d"

    group_size = 3
    if thousands is not None:
        if typ in "defgEGF%":
            pass
        elif typ in "boxX" and thousands == "_":
            group_size = 4
        else:
            raise ValueError("Cannot specify '%s' with '%s'." % (thousands, typ))

    if typ not in "bcdoxXn":
        raise ValueError(
            "Unknown format code '%s' for object of type 'int'" % typ)

    if precision != -1:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_0:
        raise ValueError(
            "Negative zero coercion (z) not allowed in integer format specifier")

    sign_char = ""
    prefix = ""
    remainder = ""
    digits = ""
    toupper = False

    if typ == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError(
                "Alternate form (#) not allowed with integer format specifier 'c'")
        if value < 0 or value > 0x10FFFF:
            raise OverflowError("%c arg not in range(0x110000)")
        remainder = chr(value)
    else:
        if value < 0:
            sign_char = "-"
        a = -value if value < 0 else value
        if typ == "b":
            digits = bin(a)[2:]
            if alternate:
                prefix = "0b"
        elif typ == "o":
            digits = oct(a)[2:]
            if alternate:
                prefix = "0o"
        elif typ in "xX":
            digits = hex(a)[2:]
            if alternate:
                prefix = "0x"
            if typ == "X":
                toupper = True
        else:  # 'd' or 'n'
            digits = str(a)

    # sign
    if sign == "+":
        out_sign = "-" if sign_char == "-" else "+"
    elif sign == " ":
        out_sign = "-" if sign_char == "-" else " "
    else:
        out_sign = "-" if sign_char == "-" else ""

    n_non_digit = len(out_sign) + len(prefix) + len(remainder)

    if fill == "0" and align == "=":
        min_width = width - n_non_digit
    else:
        min_width = 0

    if len(digits) == 0:
        grouped = ""
    else:
        grouped = _group(digits, min_width, thousands or "", group_size)

    if toupper:
        prefix = prefix.upper()
        grouped = grouped.upper()

    lpad = spad = rpad = 0
    n_padding = width - (n_non_digit + len(grouped))
    if n_padding > 0:
        if align == "<":
            rpad = n_padding
        elif align == "^":
            lpad = n_padding // 2
            rpad = n_padding - lpad
        elif align == "=":
            spad = n_padding
        else:
            lpad = n_padding

    return (fill * lpad + out_sign + prefix + fill * spad +
            grouped + remainder + fill * rpad)
