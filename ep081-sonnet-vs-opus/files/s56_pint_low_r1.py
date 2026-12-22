"""A pure-Python reimplementation of int(s, base) for str arguments."""

import operator
import sys
import unicodedata

# CPython leaves ASCII characters untouched and then skips only C-locale
# whitespace, so \x1c-\x1f are NOT accepted, although str.strip() removes them.
_ASCII_SPACE = " \t\n\v\f\r"

_DIGITS = {ch: i for i, ch in enumerate("0123456789abcdefghijklmnopqrstuvwxyz")}
_DIGITS.update({ch.upper(): value for ch, value in list(_DIGITS.items())})

_PREFIXES = {"x": 16, "X": 16, "o": 8, "O": 8, "b": 2, "B": 2}


def _normalize(ch: str) -> str:
    """Map non-ASCII whitespace and decimal digits to their ASCII forms."""
    if ord(ch) < 127:
        return ch
    if ch.isspace():
        return " "
    value = unicodedata.decimal(ch, None)
    if value is None:
        return "?"
    return "0123456789"[value]


def parse_int(s: str, base: int = 10) -> int:
    """Return the same result as int(s, base), raising ValueError likewise."""
    base = operator.index(base)
    if not isinstance(s, str):
        raise TypeError("parse_int() argument must be a str")
    if base != 0 and not 2 <= base <= 36:
        raise ValueError("int() base must be >= 2 and <= 36, or 0")

    error = f"invalid literal for int() with base {base}: {s!r}"
    text = "".join(map(_normalize, s)).strip(_ASCII_SPACE)

    negative = text.startswith("-")
    if text.startswith(("+", "-")):
        text = text[1:]

    prefix_base = _PREFIXES.get(text[1:2]) if text.startswith("0") else None
    must_be_zero = False
    if base == 0:
        if prefix_base is not None:
            base = prefix_base
        else:
            base = 10
            # A leading zero without a prefix is only valid for zero itself.
            must_be_zero = text.startswith("0")

    if prefix_base == base:
        text = text[2:]
        if text.startswith("_"):
            text = text[1:]

    # Underscores may only appear singly, between two digits.
    if text.startswith("_") or text.endswith("_") or "__" in text:
        raise ValueError(error)
    digits = text.replace("_", "")
    if not digits:
        raise ValueError(error)

    values = []
    for ch in digits:
        value = _DIGITS.get(ch)
        if value is None or value >= base:
            raise ValueError(error)
        values.append(value)

    # The digit limit applies only to bases that are not powers of two.
    if base & (base - 1):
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

    return -result if negative else result
