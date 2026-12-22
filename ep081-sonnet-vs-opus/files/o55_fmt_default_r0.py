"""Re-implementation of Python 3.11's format(int, spec) without calling format()."""

_PY_SSIZE_T_MAX = (1 << 63) - 1
_FLOAT_TYPES = "eEfFgG%"
_INT_TYPES = "bcdoxXn"


def _type_repr(ch):
    if 32 < ord(ch) < 128:
        return ch
    return "\\x" + hex(ord(ch))[2:]


def _group(digits, size, sep, min_width):
    """Mimic CPython's _PyUnicode_InsertThousandsGrouping."""
    if sep is None:
        # No grouping: only left-pad with zeros up to min_width.
        need = max(len(digits), min_width, 1)
        return "0" * (need - len(digits)) + digits
    remaining = len(digits)
    mw = min_width
    parts = []
    while True:
        l = min(size, max(remaining, mw, 1))
        n_zeros = max(0, l - remaining)
        n_chars = max(0, min(remaining, l))
        parts.append("0" * n_zeros + digits[remaining - n_chars:remaining])
        remaining -= n_chars
        mw -= l
        if remaining <= 0 and mw <= 0:
            break
        mw -= len(sep)
    return sep.join(reversed(parts))


def _get_integer(spec, pos):
    """Parse a run of decimal digits. Returns (value or -1, new_pos)."""
    n = len(spec)
    acc = 0
    count = 0
    while pos < n and spec[pos].isdecimal():
        d = int(spec[pos])
        if acc > (_PY_SSIZE_T_MAX - d) // 10:
            raise ValueError("Too many decimal digits in format string")
        acc = acc * 10 + d
        pos += 1
        count += 1
    return (acc if count else -1), pos, count


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)
    v = int(value)
    n = len(spec)
    pos = 0

    fill = " "
    fill_specified = False
    align = ">"
    align_specified = False

    if n >= 2 and spec[1] in "<>=^":
        fill = spec[0]
        align = spec[1]
        fill_specified = align_specified = True
        pos = 2
    elif n >= 1 and spec[0] in "<>=^":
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

    width, pos, _ = _get_integer(spec, pos)

    thousands = None  # None, ',' or '_'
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
        precision, pos, cnt = _get_integer(spec, pos)
        if cnt == 0:
            raise ValueError("Format specifier missing precision")

    if n - pos > 1:
        raise ValueError(
            "Invalid format specifier '%s' for object of type 'int'" % spec)
    typ = spec[pos] if n - pos == 1 else "d"

    group_size = 3
    if thousands is not None:
        if typ in "defgEGF%":
            pass
        elif typ in "boxX" and thousands == "_":
            group_size = 4
        else:
            raise ValueError("Cannot specify '%s' with '%s'."
                             % (thousands, _type_repr(typ)))

    if typ in _FLOAT_TYPES:
        raise NotImplementedError("float presentation types are not supported")
    if typ not in _INT_TYPES:
        raise ValueError("Unknown format code '%s' for object of type 'int'"
                         % _type_repr(typ))

    if precision != -1:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_0:
        raise ValueError(
            "Negative zero coercion (z) not allowed in integer format specifier")

    prefix = ""
    remainder = ""
    digits = ""
    sign_char = ""
    if typ == "c":
        if sign != "":
            raise ValueError(
                "Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError(
                "Alternate form (#) not allowed with integer format specifier 'c'")
        if v < 0 or v > 0x10FFFF:
            raise OverflowError("%c arg not in range(0x110000)")
        remainder = chr(v)
    else:
        a = -v if v < 0 else v
        if v < 0:
            sign_char = "-"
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
        else:
            digits = str(a)

    if sign == "+":
        sign_out = "-" if sign_char == "-" else "+"
    elif sign == " ":
        sign_out = "-" if sign_char == "-" else " "
    else:
        sign_out = "-" if sign_char == "-" else ""

    non_digit = len(sign_out) + len(prefix) + len(remainder)
    if fill == "0" and align == "=":
        min_width = width - non_digit
    else:
        min_width = 0

    if digits == "":
        grouped = ""
    else:
        grouped = _group(digits, group_size, thousands, min_width)

    if typ == "X":
        grouped = grouped.upper()
        prefix = prefix.upper()

    lpad = spad = rpad = 0
    padding = width - (non_digit + len(grouped))
    if padding > 0:
        if align == "<":
            rpad = padding
        elif align == "^":
            lpad = padding // 2
            rpad = padding - lpad
        elif align == "=":
            spad = padding
        else:
            lpad = padding

    return (fill * lpad + sign_out + prefix + fill * spad + grouped
            + remainder + fill * rpad)
