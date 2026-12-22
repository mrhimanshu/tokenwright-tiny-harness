import operator
import sys
import unicodedata

_ASCII_SPACE = " \t\n\r\v\f"
_DIGITS = {c: i for i, c in enumerate("0123456789abcdefghijklmnopqrstuvwxyz")}
_DIGITS.update({c.upper(): i for c, i in list(_DIGITS.items())})
_PREFIX_BASE = {"b": 2, "B": 2, "o": 8, "O": 8, "x": 16, "X": 16}
_LIMIT_THRESHOLD = 640  # CPython never applies the digit limit below this


def _to_ascii(s):
    """Map Unicode spaces to ' ' and decimal digits to '0'..'9'."""
    if s.isascii():
        return s
    out = []
    for ch in s:
        if ch < "\x7f":
            out.append(ch)
        elif ch.isspace():
            out.append(" ")
        else:
            d = unicodedata.decimal(ch, None)
            out.append("?" if d is None else "0123456789"[d])
    return "".join(out)


def _combine(values, base):
    """Combine digit values (most significant first) in subquadratic time."""
    power = base
    while len(values) > 1:
        if len(values) % 2:
            values.insert(0, 0)
        values = [
            values[i] * power + values[i + 1] for i in range(0, len(values), 2)
        ]
        power *= power
    return values[0]


def parse_int(s: str, base: int = 10) -> int:
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a string")
    base = operator.index(base)
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    original_base = base

    def invalid():
        return ValueError(
            f"invalid literal for int() with base {original_base}: {s!r}"
        )

    text = _to_ascii(s).strip(_ASCII_SPACE)

    negative = False
    if text[:1] in ("+", "-"):
        negative = text[0] == "-"
        text = text[1:]

    prefix_base = None
    if text[:1] == "0":
        prefix_base = _PREFIX_BASE.get(text[1:2])

    must_be_zero = False
    if base == 0:
        if prefix_base is not None:
            base = prefix_base
        else:
            base = 10
            # Leading zeros are only allowed if the whole value is zero.
            must_be_zero = text[:1] == "0"

    if prefix_base is not None and prefix_base == base:
        text = text[2:]
        if text[:1] == "_":  # one underscore allowed after the prefix
            text = text[1:]

    if not text or text[0] == "_" or text[-1] == "_" or "__" in text:
        raise invalid()

    values = []
    for ch in text:
        if ch == "_":
            continue
        d = _DIGITS.get(ch)
        if d is None or d >= base:
            raise invalid()
        values.append(d)

    # Python 3.11's string conversion length limit (not for power-of-2 bases).
    if base & (base - 1) and len(values) > _LIMIT_THRESHOLD:
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        limit = get_limit() if get_limit is not None else 0
        if limit > 0 and len(values) > limit:
            raise ValueError(
                f"Exceeds the limit ({limit} digits) for integer string "
                f"conversion: value has {len(values)} digits; use "
                "sys.set_int_max_str_digits() to increase the limit"
            )

    result = _combine(values, base)
    if must_be_zero and result != 0:
        raise invalid()
    return -result if negative else result
