"""A pure-Python reimplementation of int(s, base) for str arguments (CPython 3.11)."""

import operator
import sys
import unicodedata

__all__ = ["parse_int"]

# The ASCII characters that CPython's int() skips. Note that \x1c-\x1f are
# NOT included, although str.strip() removes them.
_ASCII_SPACE = " \t\n\v\f\r"

_DIGIT_VALUES = {ch: i for i, ch in enumerate("0123456789abcdefghijklmnopqrstuvwxyz")}
_DIGIT_VALUES.update({ch.upper(): v for ch, v in list(_DIGIT_VALUES.items())})

_PREFIX_BASES = {"x": 16, "X": 16, "o": 8, "O": 8, "b": 2, "B": 2}

# CPython never applies the digit limit at or below this many digits.
_LIMIT_THRESHOLD = 640


def _to_ascii(s: str) -> str:
    """Map non-ASCII whitespace to ' ' and Unicode decimal digits to '0'-'9'.

    Any other non-ASCII character becomes '?', which is never valid.
    """
    out = []
    for ch in s:
        if ord(ch) < 127:
            out.append(ch)
        elif ch.isspace():
            out.append(" ")
        else:
            digit = unicodedata.decimal(ch, None)
            out.append("?" if digit is None else "0123456789"[digit])
    return "".join(out)


def parse_int(s: str, base: int = 10) -> int:
    """Return the same result as int(s, base), raising ValueError likewise."""
    if not isinstance(s, str):
        raise TypeError("parse_int() requires a str argument")
    base = operator.index(base)
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    error = f"invalid literal for int() with base {base}: {s!r}"
    text = _to_ascii(s).strip(_ASCII_SPACE)

    sign = 1
    if text[:1] in ("+", "-"):
        if text[0] == "-":
            sign = -1
        text = text[1:]

    prefix_base = _PREFIX_BASES.get(text[1:2]) if text[:1] == "0" else None
    must_be_zero = False
    if base == 0:
        if prefix_base is not None:
            base = prefix_base
        else:
            # A leading zero without a prefix is only allowed if the value is 0.
            must_be_zero = text[:1] == "0"
            base = 10

    if prefix_base == base:
        text = text[2:]
        # A single underscore may follow the prefix.
        if text[:1] == "_":
            text = text[1:]

    # Underscores must each sit between two digits.
    if (not text or text[0] == "_" or text[-1] == "_" or "__" in text):
        raise ValueError(error)

    digits = text.replace("_", "")
    values = []
    for ch in digits:
        value = _DIGIT_VALUES.get(ch)
        if value is None or value >= base:
            raise ValueError(error)
        values.append(value)

    # The limit applies only to bases that are not powers of two.
    if base & (base - 1) and len(values) > _LIMIT_THRESHOLD:
        get_limit = getattr(sys, "get_int_max_str_digits", None)
        limit = get_limit() if get_limit else 0
        if limit and len(values) > limit:
            raise ValueError(
                f"Exceeds the limit ({limit} digits) for integer string conversion"
            )

    result = 0
    for value in values:
        result = result * base + value

    if must_be_zero and result != 0:
        raise ValueError(error)

    return sign * result
