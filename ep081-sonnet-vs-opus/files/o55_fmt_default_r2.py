"""Re-implementation of Python 3.11's format(int, spec) for int values.

It follows CPython's Objects/stringlib / Python/formatter_unicode.c logic:
the spec parser, calc_number_widths, the thousands-grouping routine and
fill_number.
"""

import unicodedata

_PY_SSIZE_T_MAX = (1 << 63) - 1


def _get_integer(spec, pos, end):
    """Mimic CPython's get_integer: returns (value, consumed, new_pos)."""
    accumulator = 0
    numdigits = 0
    while pos < end:
        digitval = unicodedata.decimal(spec[pos], -1)
        if digitval < 0:
            break
        if accumulator > (_PY_SSIZE_T_MAX - digitval) // 10:
            raise ValueError("Too many decimal digits in format string")
        accumulator = accumulator * 10 + digitval
        pos += 1
        numdigits += 1
    return accumulator, numdigits, pos


def _group_digits(digits, min_width, group, sep):
    """Mimic _PyUnicode_InsertThousandsGrouping (group == 0: no grouping)."""
    remaining = len(digits)
    chunks = []
    seplen = len(sep)
    loop_broken = False
    if group > 0:
        while True:
            l = min(group, max(remaining, min_width, 1))
            n_zeros = max(0, l - remaining)
            n_chars = max(0, min(remaining, l))
            chunks.append("0" * n_zeros + digits[remaining - n_chars:remaining])
            remaining -= n_chars
            min_width -= l
            if remaining <= 0 and min_width <= 0:
                loop_broken = True
                break
            min_width -= seplen
    if not loop_broken:
        l = max(remaining, min_width, 1)
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        chunks.append("0" * n_zeros + digits[remaining - n_chars:remaining])
    chunks.reverse()
    return sep.join(chunks)


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    end = len(spec)
    pos = 0
    fill_char = " "
    align = ">"
    fill_char_specified = False
    align_specified = False
    alternate = False
    no_neg_0 = False
    sign = ""
    width = -1
    thousands = None  # None, ',', '_', '_4'
    precision = -1
    ftype = "d"

    # [[fill]align]
    if end - pos >= 2 and spec[pos + 1] in "<>=^":
        align = spec[pos + 1]
        fill_char = spec[pos]
        fill_char_specified = True
        align_specified = True
        pos += 2
    elif end - pos >= 1 and spec[pos] in "<>=^":
        align = spec[pos]
        align_specified = True
        pos += 1

    # sign
    if end - pos >= 1 and spec[pos] in "+- ":
        sign = spec[pos]
        pos += 1

    # z
    if end - pos >= 1 and spec[pos] == "z":
        no_neg_0 = True
        pos += 1

    # '#'
    if end - pos >= 1 and spec[pos] == "#":
        alternate = True
        pos += 1

    # '0' special case
    if not fill_char_specified and end - pos >= 1 and spec[pos] == "0":
        fill_char = "0"
        if not align_specified:
            align = "="
        pos += 1

    # width
    w, consumed, pos = _get_integer(spec, pos, end)
    width = w if consumed else -1

    # grouping
    if end - pos >= 1 and spec[pos] == ",":
        thousands = ","
        pos += 1
    if end - pos >= 1 and spec[pos] == "_":
        if thousands is not None:
            raise ValueError("Cannot specify both ',' and '_'.")
        thousands = "_"
        pos += 1
    if end - pos >= 1 and spec[pos] == ",":
        if thousands == "_":
            raise ValueError("Cannot specify both ',' and '_'.")

    # precision
    if end - pos >= 1 and spec[pos] == ".":
        pos += 1
        p, consumed, pos = _get_integer(spec, pos, end)
        if consumed == 0:
            raise ValueError("Format specifier missing precision")
        precision = p

    if end - pos > 1:
        raise ValueError(
            "Invalid format specifier '%s' for object of type 'int'" % spec)
    if end - pos == 1:
        ftype = spec[pos]
        pos += 1

    if thousands is not None:
        if ftype in ("d", "e", "f", "g", "E", "G", "%", "F"):
            pass
        elif ftype in ("b", "o", "x", "X") and thousands == "_":
            thousands = "_4"
        else:
            if thousands == ",":
                raise ValueError("Cannot specify ',' with '%s'." % ftype)
            raise ValueError("Cannot specify '_' with '%s'." % ftype)

    if ftype in ("e", "E", "f", "F", "g", "G", "%"):
        raise NotImplementedError("float presentation types not supported")
    if ftype not in ("b", "c", "d", "o", "x", "X", "n"):
        raise ValueError(
            "Unknown format code '%s' for object of type 'int'" % ftype)

    # format_long_internal
    if precision != -1:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_0:
        raise ValueError("Negative zero coercion (z) not allowed in integer "
                         "format specifier")

    sign_char = ""
    prefix = ""
    digits = ""
    remainder = ""
    if ftype == "c":
        if sign:
            raise ValueError("Sign not allowed with integer format "
                             "specifier 'c'")
        if alternate:
            raise ValueError("Alternate form (#) not allowed with integer "
                             "format specifier 'c'")
        if value < 0 or value > 0x10FFFF:
            raise OverflowError("%c arg not in range(0x110000)")
        remainder = chr(value)
    else:
        v = value
        if v < 0:
            sign_char = "-"
            v = -v
        if ftype == "b":
            digits = bin(v)[2:]
            pfx = "0b"
        elif ftype == "o":
            digits = oct(v)[2:]
            pfx = "0o"
        elif ftype in ("x", "X"):
            digits = hex(v)[2:]
            pfx = "0x"
        else:
            digits = str(v)
            pfx = ""
        if alternate:
            prefix = pfx

    # locale info
    if ftype == "n" or thousands is None:
        group, sep = 0, ""
    elif thousands == ",":
        group, sep = 3, ","
    elif thousands == "_":
        group, sep = 3, "_"
    else:
        group, sep = 4, "_"

    # calc_number_widths
    if sign == "+":
        out_sign = "-" if sign_char == "-" else "+"
    elif sign == " ":
        out_sign = "-" if sign_char == "-" else " "
    else:
        out_sign = "-" if sign_char == "-" else ""

    n_non_digit_non_padding = len(out_sign) + len(prefix) + len(remainder)
    if fill_char == "0" and align == "=":
        n_min_width = width - n_non_digit_non_padding
    else:
        n_min_width = 0

    if len(digits) == 0:
        grouped = ""
    else:
        grouped = _group_digits(digits, n_min_width, group, sep)

    n_padding = width - (n_non_digit_non_padding + len(grouped))
    lpad = spad = rpad = 0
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

    if ftype == "X":
        prefix = prefix.upper()
        grouped = grouped.upper()

    return (fill_char * lpad + out_sign + prefix + fill_char * spad +
            grouped + remainder + fill_char * rpad)
