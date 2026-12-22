import unicodedata

_MAX_SSIZE = 2 ** 63 - 1


def _read_int(spec, pos):
    """Return (number or None, new position); accepts Unicode decimals."""
    start = pos
    acc = 0
    while pos < len(spec):
        d = unicodedata.decimal(spec[pos], None)
        if d is None:
            break
        acc = acc * 10 + int(d)
        if acc > _MAX_SSIZE:
            raise ValueError("Too many decimal digits in format string")
        pos += 1
    return (acc if pos > start else None), pos


def fmt(value: int, spec: str) -> str:
    if spec == "":
        return str(value)
    value = int(value)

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

    # With an explicit fill, a leading 0 is simply part of the width.
    if not fill_given and pos < end and spec[pos] == "0":
        fill = "0"
        if not align_given:
            align = "="
        pos += 1

    width, pos = _read_int(spec, pos)
    if width is None:
        width = -1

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

    precision = None
    if pos < end and spec[pos] == ".":
        precision, pos = _read_int(spec, pos + 1)
        if precision is None:
            raise ValueError("Format specifier missing precision")

    if end - pos > 1:
        raise ValueError("Invalid format specifier")
    typ = spec[pos] if pos < end else "d"

    if typ not in "bcdoxX":
        raise ValueError("Unknown format code for object of type 'int'")

    group = 3
    if sep and typ != "d":
        if typ == "c" or sep == ",":
            raise ValueError("Cannot specify '" + sep + "' with '" + typ + "'.")
        group = 4

    if precision is not None:
        raise ValueError("Precision not allowed in integer format specifier")
    if no_neg_zero:
        raise ValueError(
            "Negative zero coercion (z) not allowed in integer format specifier"
        )

    sign = ""
    prefix = ""
    if typ == "c":
        if sign_opt:
            raise ValueError("Sign not allowed with integer format specifier 'c'")
        if alternate:
            raise ValueError(
                "Alternate form (#) not allowed with integer format specifier 'c'"
            )
        if not 0 <= value <= 0x10FFFF:
            raise OverflowError("%c arg not in range(0x110000)")
        body = chr(value)
    else:
        if value < 0:
            sign = "-"
        elif sign_opt in ("+", " "):
            sign = sign_opt

        mag = abs(value)
        if typ == "d":
            body = str(mag)
        else:
            if typ == "b":
                text = bin(mag)
            elif typ == "o":
                text = oct(mag)
            else:
                text = hex(mag)
                if typ == "X":
                    text = text.upper()
            body = text[2:]
            if alternate:
                prefix = text[:2]

        if sep:
            if fill == "0" and align == "=":
                # Smallest digit count whose grouped length fills the width;
                # may overshoot by one so as not to start with a separator.
                min_width = width - len(sign) - len(prefix)
                if min_width > 0:
                    full, rest = divmod(min_width, group + 1)
                    body = body.zfill(full * group + max(rest, 1))
            first = len(body) % group
            parts = [body[:first]] if first else []
            parts.extend(
                body[i:i + group] for i in range(first, len(body), group)
            )
            body = sep.join(parts)

    pad = max(0, width - len(sign) - len(prefix) - len(body))
    if align == "=":
        return sign + prefix + fill * pad + body
    whole = sign + prefix + body
    if align == "<":
        return whole + fill * pad
    if align == "^":
        left = pad // 2
        return fill * left + whole + fill * (pad - left)
    return fill * pad + whole
