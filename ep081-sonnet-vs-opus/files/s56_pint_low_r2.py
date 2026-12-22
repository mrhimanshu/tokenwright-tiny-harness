"""A pure-Python reimplementation of int(s, base) for str arguments (CPython 3.11)."""

import operator
import sys
import unicodedata

# The whitespace CPython's integer parser accepts among ASCII characters.
# U+001C..U+001F are deliberately absent: int() rejects them.
_ASCII_SPACE = " \t\n\v\f\r"

_DIGIT_VALUES = {ch: i for i, ch in enumerate("0123456789abcdefghijklmnopqrstuvwxyz")}
_DIGIT_VALUES.update({ch.upper(): v for ch, v in list(_DIGIT_VALUES.items())})

_PREFIX_BASES = {"x": 16, "X": 16, "o": 8, "O": 8, "b": 2, "B": 2}


def _to_ascii(s: str) -> str:
    """Map non-ASCII whitespace to ' ' and non-ASCII decimal digits to '0'..'9'."""
    out = []
    for ch in s:
        if ord(ch) < 127:
            out.append(ch)
        elif ch.isspace():
            out.append(" ")
        else:
            value = unicodedata.decimal(ch, None)
            # '?' is never valid, so it makes the parse fail.
            out.append("?" if value is None else "0123456789"[value])
    return "".join(out)


def parse_int(s: str, base: int = 10) -> int:
    """Behave like int(s, base) for a str argument."""
    base = operator.index(base)
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    error = f"invalid literal for int() with base {base}: {s!r}"
    text = _to_ascii(s).strip(_ASCII_SPACE)
    pos = 0
    end = len(text)

    negative = False
    if text[:1] in ("+", "-"):
        negative = text[0] == "-"
        pos = 1

    prefix_base = None
    if text[pos:pos + 1] == "0":
        prefix_base = _PREFIX_BASES.get(text[pos + 1:pos + 2])

    must_be_zero = False
    if base == 0:
        if prefix_base is not None:
            base = prefix_base
        else:
            # "010" is invalid in base 0, but "000" and "0_0" are fine.
            must_be_zero = text[pos:pos + 1] == "0"
            base = 10

    if prefix_base == base:
        pos += 2
        if text[pos:pos + 1] == "_":
            pos += 1

    digits = []
    previous_underscore = True  # disallows a leading underscore
    while pos < end:
        ch = text[pos]
        if ch == "_":
            if previous_underscore:
                raise ValueError(error)
            previous_underscore = True
        else:
            value = _DIGIT_VALUES.get(ch)
            if value is None or value >= base:
                raise ValueError(error)
            digits.append(value)
            previous_underscore = False
        pos += 1

    # Catches both an empty digit sequence and a trailing underscore.
    if previous_underscore:
        raise ValueError(error)

    # The limit applies only to bases that are not powers of two.
    if base & (base - 1):
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        limit = get_limit() if get_limit else 0
        if limit and len(digits) > limit:
            raise ValueError(
                f"Exceeds the limit ({limit} digits) for integer string conversion"
            )

    result = 0
    for value in digits:
        result = result * base + value

    if must_be_zero and result != 0:
        raise ValueError(error)

    return -result if negative else result
