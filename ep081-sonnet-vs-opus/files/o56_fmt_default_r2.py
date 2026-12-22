import unicodedata

_MAX_SSIZE = 2**63 - 1


def _get_integer(spec, pos):
    """Parse decimal digits at pos; return (value or -1 if none, new pos)."""
    start = pos
    acc = 0
    while pos < len(spec):
        digit = unicodedata.decimal(spec[pos], -1)
        if digit < 0:
            break
        acc = acc * 10 + int(digit)
        if acc > _MAX_SSIZE:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    if pos == start:
        return -1, pos
    return acc, pos


def _group(digits, min_width, sep, size):
    """Insert separators, zero-padding to at least min_width characters."""
    remaining = len(digits)
    groups = []
    while True:
        n = min(size, max(remaining, min_width, 1))
        n_chars = min(remaining, n)
        chunk = digits[remaining - n_chars:remaining]
        groups.append("0" * (n - n_chars) + chunk)
        remaining -= n_chars
        min_width -= n
        if remaining <= 0 and min_width <= 0:
            break
        min_width -= 1  # room for the separator
    groups.reverse()
    return sep.join(groups)


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)

    end = len(spec)
    pos = 0
    fill = " "
    align = ">"
    fill_given = align_given = False

    if end >= 2 and spec[1] in "<>=^":
        fill, align = spec[0], spec[1]
        fill_given = align_given = True
        pos = 2
    elif spec[0] in "<>=^":
        align = spec[0]
        align_given = True
        pos = 1

    sign = ""
    if pos < end and spec[pos] in "+- ":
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

    # With an explicit fill, a leading 0 is simply part of the width.
    if not fill_given and pos < end and spec[pos] == "0":
        fill = "0"
        if not align_given:
            align = "="
        pos += 1

    width, pos = _get_integer(spec, pos)

    sep = ""
    if pos < end and spec[pos] in ",_":
        sep = spec[pos]
        pos += 1
        if pos < end and spec[pos] in ",_" and spec[pos] != sep:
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
    if sep and (typ == "c" or (sep == "," and typ != "d")):
        raise ValueError("Cannot specify '" + sep + "' with '" + typ + "'.")
    if precision != -1:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_zero:
        raise ValueError(
            "Negative zero coercion (z) not allowed in integer format specifier"
        )

    number = int(value)
    sign_str = ""
    prefix = ""

    if typ == "c":
        if sign:
            raise ValueError(
                "Sign not allowed with integer format specifier 'c'"
            )
        if alternate:
            raise ValueError(
                "Alternate form (#) not allowed with integer format "
                "specifier 'c'"
            )
        if not 0 <= number <= 0x10FFFF:
            raise OverflowError("%c arg not in range(0x110000)")
        body = chr(number)
    else:
        if number < 0:
            sign_str = "-"
        elif sign in ("+", " "):
            sign_str = sign

        magnitude = abs(number)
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
                min_width = width - len(sign_str) - len(prefix)
            body = _group(body, min_width, sep, 3 if typ == "d" else 4)

    lead = sign_str + prefix
    pad = max(0, width - len(lead) - len(body))
    if align == "<":
        return lead + body + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + lead + body + fill * (pad - left)
    if align == "=":
        return lead + fill * pad + body
    return fill * pad + lead + body
